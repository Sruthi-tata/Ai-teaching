from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime


class DocumentBase(BaseModel):
    filename: str
    file_type: str
    file_size: int


class DocumentCreate(DocumentBase):
    content_hash: str
    metadata: Optional[Dict[str, Any]] = None


class DocumentResponse(DocumentBase):
    id: int
    user_id: int
    upload_date: datetime
    metadata: Optional[Dict[str, Any]] = None
    
    class Config:
        from_attributes = True


class DocumentChunkBase(BaseModel):
    chunk_index: int
    content: str


class DocumentChunkCreate(DocumentChunkBase):
    document_id: int
    embedding_id: Optional[str] = None


class DocumentChunkResponse(DocumentChunkBase):
    id: int
    document_id: int
    embedding_id: Optional[str] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


class FeatureRequest(BaseModel):
    document_id: int
    parameters: Dict[str, Any]


class FeatureResponse(BaseModel):
    success: bool
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


# Feature-specific schemas
class SummarizationRequest(FeatureRequest):
    topic_name: Optional[str] = None
    page_number: Optional[int] = None


class FlashcardsRequest(FeatureRequest):
    topic: str
    difficulty: str  # Easy, Moderate, Hard
    number_of_flashcards: int


class QARequest(FeatureRequest):
    topic: str
    difficulty: str  # Easy, Moderate, Hard
    number_of_questions: int


class LecturePlanRequest(FeatureRequest):
    topic: str
    difficulty: str  # Beginner, Intermediate, Advanced
    target_audience: Optional[str] = None
    duration_minutes: int  # 30, 60, 90
    number_of_sessions: int


class ContentGapRequest(FeatureRequest):
    reference_syllabus: str


class DocumentComparisonRequest(BaseModel):
    document1_id: int
    document2_id: int


class AssignmentRequest(FeatureRequest):
    number_of_questions: int
    difficulty_levels: List[str]
    question_types: List[str]
