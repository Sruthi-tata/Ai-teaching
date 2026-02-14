from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ...database import get_db
from ...models import User, Document, DocumentChunk
from ...schemas import FlashcardsRequest, FeatureResponse
from ...core.dependencies import get_current_active_user
from ...services import rag_service, llm_service, web_search_service

router = APIRouter()


@router.post("", response_model=FeatureResponse)
async def generate_flashcards(
    request: FlashcardsRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Generate flashcards using:
    - Document content (primary)
    - Tavily Web Search (secondary fallback / enrichment)
    """
    try:
        # 1️⃣ Verify document ownership
        document = db.query(Document).filter(
            Document.id == request.document_id,
            Document.user_id == current_user.id
        ).first()

        if not document:
            return FeatureResponse(
                success=False,
                error="Document not found or access denied"
            )

       # ✅ STEP 1: Retrieve ONLY relevant chunks using RAG
        relevant_chunks = await rag_service.retrieve_relevant_chunks(
            query=request.topic,
            document_id=request.document_id,
            n_results=5  # VERY IMPORTANT
        )

        # ✅ STEP 2: Combine only relevant content
        document_content = "\n\n".join(
            chunk["content"] for chunk in relevant_chunks
        )


        # 3️⃣ Always try Web RAG (Tavily)
        web_content = ""
        try:
            web_content = await web_search_service.search_academic_content(
                topic=request.topic,
                max_results=5
            )
        except Exception as e:
            print("Web search failed:", e)

        # 4️⃣ Generate flashcards (DOC + WEB)
        flashcards = await llm_service.generate_flashcards(
            document_content=document_content,
            web_content=web_content,
            topic=request.topic,
            difficulty=request.difficulty,
            number_of_flashcards=request.number_of_flashcards
        )

        return FeatureResponse(
            success=True,
            data={
                "flashcards": flashcards,
                "number_generated": len(flashcards),
                "topic": request.topic,
                "difficulty": request.difficulty,
                "sources_used": {
                    "document": bool(document_content),
                    "web_search": bool(web_content)
                }
            }
        )

    except Exception as e:
        return FeatureResponse(
            success=False,
            error=f"Error generating flashcards: {str(e)}"
        )
