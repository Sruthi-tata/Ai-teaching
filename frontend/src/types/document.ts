export interface Document {
  id: number;
  user_id: number;
  filename: string;
  file_type: string;
  file_size: number;
  content_hash: string;
  upload_date: string;
  metadata?: {
    file_path?: string;
    total_text_length?: number;
    num_chunks?: number;
  };
}

export interface DocumentChunk {
  id: number;
  document_id: number;
  chunk_index: number;
  content: string;
  embedding_id?: string;
  created_at: string;
}

export interface FeatureRequest {
  document_id: number;
  parameters: Record<string, any>;
}

export interface FeatureResponse {
  success: boolean;
  data?: Record<string, any>;
  error?: string;
}

// Feature-specific request types
export interface SummarizationRequest extends FeatureRequest {
  topic_name?: string;
  page_number?: number;
}

export interface FlashcardsRequest extends FeatureRequest {
  topic: string;
  difficulty: 'Easy' | 'Moderate' | 'Hard';
  number_of_flashcards: number;
}

export interface Flashcard {
  question: string;
  answer: string;
  difficulty: string;
  source: 'document' | 'web';
}

export interface QARequest extends FeatureRequest {
  topic: string;
  difficulty: 'Easy' | 'Moderate' | 'Hard';
  number_of_questions: number;
}

export interface QA {
  question: string;
  answer: string;
  difficulty: string;
  source: 'document' | 'web' | 'both';
}

export interface LecturePlanRequest extends FeatureRequest {
  topic: string;
  difficulty: 'Beginner' | 'Intermediate' | 'Advanced';
  target_audience?: string;
  duration_minutes: number; // 30, 60, 90
  number_of_sessions: number;
}

export interface LecturePlan {
  title: string;
  learning_objectives: string[];
  prerequisites: string[];
  sessions: Session[];
  teaching_methodology: string;
  student_activities: string[];
  assignments: string[];
  references: {
    document: boolean;
    web: boolean;
  };
}

export interface Session {
  session_number: number;
  title: string;
  duration_minutes: number;
  topics: string[];
  activities: string[];
  key_points: string[];
}

export interface ContentGapRequest extends FeatureRequest {
  reference_syllabus: string;
}

export interface DocumentComparisonRequest {
  document1_id: number;
  document2_id: number;
}

export interface AssignmentRequest extends FeatureRequest {
  number_of_questions: number;
  difficulty_levels: string[];
  question_types: string[];
}
