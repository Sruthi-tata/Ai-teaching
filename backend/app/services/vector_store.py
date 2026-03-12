import chromadb
from chromadb.config import Settings as ChromaSettings
from typing import List, Dict, Any, Optional
from ..config import settings


class VectorStore:
    """ChromaDB vector store for document embeddings."""
    
    def __init__(self):
        self.client = chromadb.PersistentClient(path=settings.chroma_db_path)
        self.collection = self.client.get_or_create_collection(
            name="documents",
            metadata={"hnsw:space": "cosine"}
        )
        # Initialize embedding model once
        from sentence_transformers import SentenceTransformer
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
    
    def add_documents(self, documents: List[str], metadata: List[Dict[str, Any]], ids: List[str]) -> List[str]:
        """Add documents to vector store."""
        try:
            self.collection.add(
                documents=documents,
                metadatas=metadata,
                ids=ids
            )
            return ids
        except Exception as e:
            raise Exception(f"Error adding documents to vector store: {str(e)}")
    
    def search_documents(self, query: str, n_results: int = 5) -> Dict[str, Any]:
        """Search for similar documents."""
        try:
            # Use pre-initialized embedding model
            query_embedding = self.embedding_model.encode([query]).tolist()
            
            results = self.collection.query(
                query_embeddings=query_embedding,
                n_results=n_results
            )
            return results
        except Exception as e:
            raise Exception(f"Error searching documents: {str(e)}")
    
    def get_document_by_id(self, doc_id: str) -> Dict[str, Any]:
        """Get document by ID."""
        try:
            results = self.collection.get(ids=[doc_id])
            return results
        except Exception as e:
            raise Exception(f"Error getting document: {str(e)}")
    
    def delete_documents(self, ids: List[str]) -> bool:
        """Delete documents by IDs."""
        try:
            self.collection.delete(ids=ids)
            return True
        except Exception as e:
            raise Exception(f"Error deleting documents: {str(e)}")
    
    def update_documents(self, ids: List[str], documents: List[str], metadata: List[Dict[str, Any]]) -> bool:
        """Update documents."""
        try:
            self.collection.update(
                ids=ids,
                documents=documents,
                metadatas=metadata
            )
            return True
        except Exception as e:
            raise Exception(f"Error updating documents: {str(e)}")


# Global vector store instance
vector_store = VectorStore()
