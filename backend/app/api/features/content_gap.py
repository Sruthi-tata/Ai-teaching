from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ...database import get_db
from ...models import User
from ...schemas import ContentGapRequest, FeatureResponse
from ...core.dependencies import get_current_active_user
from ...services import rag_service, llm_service

router = APIRouter()


@router.post("/content-gap", response_model=FeatureResponse)
async def detect_content_gaps(
    request: ContentGapRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Detect content gaps in document compared to reference syllabus."""
    try:
        # Get document content
        result = await rag_service.answer_question(
            "Provide comprehensive content analysis for gap detection",
            request.document_id
        )
        
        # Detect content gaps
        gaps = await llm_service.detect_content_gaps(
            result["answer"],
            request.reference_syllabus
        )
        
        return FeatureResponse(
            success=True,
            data={
                "content_gaps": gaps,
                "reference_syllabus": request.reference_syllabus
            }
        )
    except Exception as e:
        return FeatureResponse(
            success=False,
            error=f"Error detecting content gaps: {str(e)}"
        )
