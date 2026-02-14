from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ...database import get_db
from ...models import User, Document
from ...schemas import DocumentComparisonRequest, FeatureResponse
from ...core.dependencies import get_current_active_user
from ...services import rag_service, llm_service

router = APIRouter()


@router.post("/document-comparison", response_model=FeatureResponse)
async def compare_documents(
    request: DocumentComparisonRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Compare two documents and highlight similarities and differences."""
    try:
        # Verify document ownership
        doc1 = db.query(Document).filter(
            Document.id == request.document1_id,
            Document.user_id == current_user.id
        ).first()
        
        doc2 = db.query(Document).filter(
            Document.id == request.document2_id,
            Document.user_id == current_user.id
        ).first()
        
        if not doc1 or not doc2:
            return FeatureResponse(
                success=False,
                error="One or both documents not found"
            )
        
        # Get content from both documents
        result1 = await rag_service.answer_question(
            "Provide comprehensive content summary",
            request.document1_id
        )
        
        result2 = await rag_service.answer_question(
            "Provide comprehensive content summary",
            request.document2_id
        )
        
        # Compare documents
        comparison = await llm_service.compare_documents(
            result1["answer"],
            result2["answer"]
        )
        
        return FeatureResponse(
            success=True,
            data={
                "comparison": comparison,
                "document1_id": request.document1_id,
                "document2_id": request.document2_id,
                "document1_name": doc1.filename,
                "document2_name": doc2.filename
            }
        )
    except Exception as e:
        return FeatureResponse(
            success=False,
            error=f"Error comparing documents: {str(e)}"
        )
