import apiService from './api';
import { Document, DocumentChunk, FeatureResponse, ContentGapRequest, DocumentComparisonRequest, AssignmentGeneratorRequest } from '../types/document';
import {
  SummarizationRequest,
  FlashcardsRequest,
  QARequest,
  LecturePlanRequest
} from '../types/document';

class DocumentService {
  async uploadDocument(file: File): Promise<Document> {
    return await apiService.uploadFile<Document>('/api/documents/upload', file);
  }

  async getDocuments(skip = 0, limit = 50): Promise<Document[]> {
    return await apiService.get<Document[]>('/api/documents/', { skip, limit });
  }

  async getDocument(documentId: number): Promise<Document> {
    return await apiService.get<Document>(`/api/documents/${documentId}`);
  }

  async getDocumentChunks(documentId: number): Promise<DocumentChunk[]> {
    return await apiService.get<DocumentChunk[]>(`/api/documents/${documentId}/chunks`);
  }

  async deleteDocument(documentId: number): Promise<{ message: string }> {
    return await apiService.delete<{ message: string }>(`/api/documents/${documentId}`);
  }

  // Feature endpoints
  async summarizeDocument(request: SummarizationRequest): Promise<FeatureResponse> {
    return await apiService.post<FeatureResponse>('/api/features/summarization/summarize', request);
  }

  async generateFlashcards(request: FlashcardsRequest): Promise<FeatureResponse> {
    return await apiService.post<FeatureResponse>('/api/features/flashcards', request);
  }

  async generateQuestions(request: QARequest): Promise<FeatureResponse> {
    return await apiService.post<FeatureResponse>('/api/features/qa', request);
  }

  async generateLecturePlan(request: LecturePlanRequest): Promise<FeatureResponse> {
    return await apiService.post<FeatureResponse>('/api/features/lecture-plan', request);
  }

  async detectContentGaps(request: ContentGapRequest): Promise<FeatureResponse> {
    return await apiService.post<FeatureResponse>('/api/features/content-gap', request);
  }

  async compareDocuments(request: DocumentComparisonRequest): Promise<FeatureResponse> {
    return await apiService.post<FeatureResponse>('/api/features/document-comparison', request);
  }

  async generateAssignment(request: AssignmentGeneratorRequest): Promise<FeatureResponse> {
    return await apiService.post<FeatureResponse>('/api/features/assignment-generator', request);
  }
}

export const documentService = new DocumentService();
export default documentService;
