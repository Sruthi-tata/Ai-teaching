from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ...database import get_db
from ...models import User, Document, DocumentChunk
from ...schemas import AssignmentGeneratorRequest, FeatureResponse
from ...core.dependencies import get_current_active_user
from ...services import rag_service, llm_service

router = APIRouter()


@router.post("", response_model=FeatureResponse)
async def generate_assignment(
    request: AssignmentGeneratorRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Generate assignment questions based on uploaded document with user-specified parameters.
    """
    
    try:
        # 1. Verify document ownership
        document = db.query(Document).filter(
            Document.id == request.document_id,
            Document.user_id == current_user.id
        ).first()

        if not document:
            return FeatureResponse(
                success=False,
                error="Document not found or access denied"
            )

        # 2. Get content from document using RAG first
        print(f"Assignment Generator - Document ID: {request.document_id}")  # Debug log
        
        chunks = await rag_service.retrieve_relevant_chunks(
            query="main topics concepts content summary",
            document_id=request.document_id,
            n_results=10
        )
        
        print(f"Assignment Generator - RAG Chunks: {len(chunks)}")  # Debug log

        # Fallback to database chunks if RAG fails
        if not chunks:
            print("RAG failed, trying database chunks")  # Debug log
            db_chunks = db.query(DocumentChunk).filter(
                DocumentChunk.document_id == request.document_id
            ).limit(15).all()
            
            if db_chunks:
                print(f"Found {len(db_chunks)} database chunks")  # Debug log
                content = "\n\n".join(chunk.content for chunk in db_chunks)[:3000]
            else:
                print("No content found in database either")  # Debug log
                return FeatureResponse(
                    success=False,
                    error="Unable to extract content from document"
                )
        else:
            content = "\n\n".join(chunk["content"] for chunk in chunks)[:3000]

        print(f"Final content length: {len(content)}")  # Debug log

        if not content.strip():
            return FeatureResponse(
                success=False,
                error="Document appears to be empty or inaccessible"
            )

        # 3. Generate assignment
        assignment = await llm_service.generate_assignment(
            document_content=content,
            document_title=document.filename,
            number_of_questions=request.number_of_questions,
            total_marks=request.total_marks,
            difficulty_level=request.difficulty_level,
            question_types=request.question_types,
            topics=request.topics
        )

        # 4. Return response
        return FeatureResponse(
            success=True,
            data={
                "assignment": assignment,
                "document_info": {
                    "id": document.id,
                    "filename": document.filename,
                    "file_type": document.file_type
                },
                "generation_params": {
                    "number_of_questions": request.number_of_questions,
                    "total_marks": request.total_marks,
                    "difficulty_level": request.difficulty_level,
                    "question_types": request.question_types,
                    "topics": request.topics
                }
            }
        )
    except Exception as e:
        print(f"Assignment Generator Error: {e}")  # Debug log
        return FeatureResponse(
            success=False,
            error=f"Error generating assignment: {str(e)}"
        )
