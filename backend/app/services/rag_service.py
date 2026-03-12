from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session

from ..models import Document, DocumentChunk
from .vector_store import vector_store
from .llm_service import llm_service
from .web_search_service import web_search_service
from ..config import settings



class RAGService:
    """Retrieval-Augmented Generation (RAG) service."""

    # -------------------------
    # INGEST DOCUMENT
    # -------------------------
    async def ingest_document(self, db: Session, document_id: int) -> bool:
        try:
            document = db.query(Document).filter(Document.id == document_id).first()
            if not document:
                raise Exception(f"Document with id {document_id} not found")

            chunks = (
                db.query(DocumentChunk)
                .filter(DocumentChunk.document_id == document_id)
                .order_by(DocumentChunk.chunk_index)
                .all()
            )

            if not chunks:
                raise Exception("No chunks found")

            texts = [chunk.content for chunk in chunks]
            metadatas = [
                {
                    "document_id": document_id,
                    "chunk_index": chunk.chunk_index,
                    "filename": document.filename,
                    "file_type": document.file_type,
                }
                for chunk in chunks
            ]
            ids = [f"doc_{document_id}_chunk_{chunk.chunk_index}" for chunk in chunks]

            embedding_ids = vector_store.add_documents(texts, metadatas, ids)

            for i, chunk in enumerate(chunks):
                chunk.embedding_id = embedding_ids[i]

            db.commit()
            return True

        except Exception as e:
            db.rollback()
            raise Exception(f"Error ingesting document: {str(e)}")

    # -------------------------
    # RETRIEVE CHUNKS
    # -------------------------
    async def retrieve_relevant_chunks(
        self,
        query: str,
        document_id: Optional[int] = None,
        n_results: int = 5,
    ) -> List[Dict[str, Any]]:

        try:
            print(f"RAG Query: {query}")  # Debug log
            print(f"Document ID filter: {document_id}")  # Debug log
            
            results = vector_store.search_documents(query, n_results=n_results)
            print(f"Vector store results: {results}")  # Debug log
            
            if not results or not results.get("documents"):
                print("No documents found in vector store")  # Debug log
                return []

            docs = results["documents"][0]
            metas = results.get("metadatas", [[]])[0]
            dists = results.get("distances", [[]])[0]

            print(f"Found {len(docs)} documents")  # Debug log

            retrieved = []

            for i, doc in enumerate(docs):
                meta = metas[i] if i < len(metas) else {}
                dist = dists[i] if i < len(dists) else 1.0

                print(f"Document {i}: {meta.get('document_id')} vs filter {document_id}")  # Debug log

                if document_id and meta.get("document_id") != document_id:
                    print(f"Skipping document {i} - document_id mismatch")  # Debug log
                    continue

                retrieved.append(
                    {
                        "content": doc,
                        "metadata": meta,
                        "similarity_score": round(1 - dist, 4),
                        "document_id": meta.get("document_id"),
                        "chunk_index": meta.get("chunk_index"),
                    }
                )

            print(f"Retrieved {len(retrieved)} chunks after filtering")  # Debug log
            return retrieved

        except Exception as e:
            print(f"Error retrieving chunks: {e}")  # Debug log
            raise Exception(f"Error retrieving chunks: {str(e)}")

    # -------------------------
    # GENERATE RESPONSE (Q&A)
    # -------------------------
    async def generate_response(
        self,
        query: str,
        context_chunks: List[Dict[str, Any]],
    ) -> str:

        try:
            context = "\n\n---\n\n".join(chunk["content"] for chunk in context_chunks)

            prompt = f"""
You are an AI Teaching Assistant.

Context:
{context}

Question:
{query}

Answer clearly and accurately using only the provided context.
"""

            return await llm_service.generate_text(prompt)

        except Exception as e:
            raise Exception(f"Error generating response: {str(e)}")

    # -------------------------
    # ANSWER QUESTION (RAG)
    # -------------------------
    async def answer_question(
        self,
        query: str,
        document_id: Optional[int] = None,
    ) -> Dict[str, Any]:

        try:
            chunks = await self.retrieve_relevant_chunks(query, document_id)

            if not chunks:
                return {
                    "answer": "No relevant information found.",
                    "sources": [],
                    "confidence": "low",
                }

            answer = await self.generate_response(query, chunks)

            avg_score = sum(c["similarity_score"] for c in chunks) / len(chunks)
            confidence = (
                "high" if avg_score > 0.8 else "medium" if avg_score > 0.6 else "low"
            )

            return {
                "answer": answer,
                "confidence": confidence,
                "sources": [
                    {
                        "document_id": c["document_id"],
                        "chunk_index": c["chunk_index"],
                        "similarity_score": c["similarity_score"],
                    }
                    for c in chunks
                ],
            }

        except Exception as e:
            raise Exception(f"Error answering question: {str(e)}")

    # -------------------------
# 🌍 DOCUMENT + WEB RAG SUMMARY
# -------------------------
async def summarize_document(
    self,
    db: Session,
    document_id: int,
    topic: Optional[str] = None,
) -> str:

    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise Exception("Document not found")

    chunks = (
        db.query(DocumentChunk)
        .filter(DocumentChunk.document_id == document_id)
        .order_by(DocumentChunk.chunk_index)
        .all()
    )

    if not chunks:
        raise Exception("No document content found")

    # -------------------------
    # DOCUMENT CONTEXT
    # -------------------------
    doc_content = "\n\n".join(chunk.content for chunk in chunks)

    # -------------------------
    # 🌐 WEB CONTEXT (TAVILY)
    # -------------------------
    web_context = ""
    if settings.enable_web_rag and topic:
        print("🌐 WEB RAG ENABLED — CALLING TAVILY")
        web_results = await web_search_service.search(topic)

        if web_results:
            web_context = "\n".join(
                f"- {item['content']}"
                for item in web_results[:5]
            )

    # -------------------------
    # COMBINED PROMPT
    # -------------------------
    final_prompt = f"""
You are an academic AI Teaching Assistant.

PRIMARY SOURCE (DOCUMENT):
{doc_content}

SECONDARY SOURCE (WEB — use only if helpful):
{web_context}

TASK:
Generate a structured academic summary.

RULES:
- Document content is the MAIN source
- Web content is ONLY for enrichment or missing explanations
- Clearly explain concepts
- You MAY add examples if not present in document
- Do NOT invent facts
"""

    return await llm_service.generate_text(
        final_prompt,
        temperature=0.4,
    )



# 🌍 Global instance
rag_service = RAGService()
