import React, { useState } from 'react';
import { Document, AssignmentGeneratorRequest } from '../../types/document';
import documentService from '../../services/documentService';
import FileUpload from '../common/FileUpload';
import LoadingSpinner from '../common/LoadingSpinner';
import ErrorMessage from '../common/ErrorMessage';

interface AssignmentQuestion {
  id: number;
  type: string;
  difficulty: string;
  marks: number;
  topic: string;
  question: string;
  options?: string[];
  correct_answer: string;
  explanation: string;
  marking_scheme: string;
}

interface Assignment {
  assignment_title: string;
  total_marks: number;
  difficulty_level: string;
  time_estimate_minutes: string;
  questions: AssignmentQuestion[];
  answer_key: string;
  marking_guide: string;
}

const AssignmentGenerator: React.FC = () => {
  const [documents, setDocuments] = useState<Document[]>([]);
  const [selectedDocument, setSelectedDocument] = useState<Document | null>(null);
  const [uploadedFile, setUploadedFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [assignment, setAssignment] = useState<Assignment | null>(null);

  // Form states
  const [numberOfQuestions, setNumberOfQuestions] = useState(10);
  const [totalMarks, setTotalMarks] = useState(100);
  const [difficultyLevel, setDifficultyLevel] = useState('intermediate');
  const [questionTypes, setQuestionTypes] = useState(['multiple_choice', 'short_answer']);
  const [topics, setTopics] = useState<string[]>(['']);

  React.useEffect(() => {
    loadDocuments();
  }, []);

  const loadDocuments = async () => {
    try {
      const docs = await documentService.getDocuments();
      setDocuments(docs);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load documents');
    }
  };

  const handleFileSelect = (file: File) => {
    setUploadedFile(file);
    setError(null);
  };

  const handleClearFile = () => {
    setUploadedFile(null);
  };

  const handleUploadDocument = async () => {
    if (!uploadedFile) {
      setError('Please select a file to upload');
      return;
    }

    try {
      setUploading(true);
      setError(null);
      const document = await documentService.uploadDocument(uploadedFile);
      setDocuments(prev => [document, ...prev]);
      setSelectedDocument(document);
      setUploadedFile(null);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to upload document');
    } finally {
      setUploading(false);
    }
  };

  const handleGenerateAssignment = async () => {
    if (!selectedDocument) {
      setError('Please select a document');
      return;
    }

    if (numberOfQuestions < 1 || numberOfQuestions > 50) {
      setError('Number of questions must be between 1 and 50');
      return;
    }

    if (totalMarks < 10 || totalMarks > 500) {
      setError('Total marks must be between 10 and 500');
      return;
    }

    if (questionTypes.length === 0) {
      setError('Please select at least one question type');
      return;
    }

    const filteredTopics = topics.filter(topic => topic.trim());
    if (filteredTopics.length === 0) {
      setError('Please specify at least one topic');
      return;
    }

    try {
      setLoading(true);
      setError(null);
      setAssignment(null);

      const request: AssignmentGeneratorRequest = {
        document_id: selectedDocument.id,
        parameters: {},
        number_of_questions: numberOfQuestions,
        total_marks: totalMarks,
        difficulty_level: difficultyLevel,
        question_types: questionTypes,
        topics: filteredTopics
      };

      const response = await documentService.generateAssignment(request);
      
      if (response.success && response.data?.assignment) {
        setAssignment(response.data.assignment);
      } else {
        setError(response.error || 'Failed to generate assignment');
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to generate assignment');
    } finally {
      setLoading(false);
    }
  };

  const handleTopicChange = (index: number, value: string) => {
    const newTopics = [...topics];
    newTopics[index] = value;
    setTopics(newTopics);
  };

  const addTopic = () => {
    setTopics([...topics, '']);
  };

  const removeTopic = (index: number) => {
    if (topics.length > 1) {
      setTopics(topics.filter((_, i) => i !== index));
    }
  };

  const toggleQuestionType = (type: string) => {
    if (questionTypes.includes(type)) {
      setQuestionTypes(questionTypes.filter(t => t !== type));
    } else {
      setQuestionTypes([...questionTypes, type]);
    }
  };

  const getQuestionTypeIcon = (type: string) => {
    switch (type) {
      case 'multiple_choice': return '🔘';
      case 'short_answer': return '📝';
      case 'essay': return '📄';
      case 'true_false': return '✅';
      default: return '❓';
    }
  };

  const getDifficultyColor = (difficulty: string) => {
    switch (difficulty) {
      case 'beginner': return 'bg-green-100 text-green-800';
      case 'intermediate': return 'bg-yellow-100 text-yellow-800';
      case 'advanced': return 'bg-red-100 text-red-800';
      default: return 'bg-gray-100 text-gray-800';
    }
  };

  return (
    <div className="p-6">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-900">Assignment Generator</h1>
        <p className="text-gray-600">Generate customized assignment questions based on your document</p>
      </div>

      {error && <ErrorMessage message={error} />}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Left Column - Configuration */}
        <div className="space-y-6">
          {/* Document Upload/Selection */}
          <div className="bg-white p-6 rounded-lg shadow-sm border border-gray-200">
            <h2 className="text-lg font-medium text-gray-900 mb-4">Select Document</h2>
            
            <FileUpload
              onFileSelect={handleFileSelect}
              selectedFile={uploadedFile}
              onClearFile={handleClearFile}
              className="mb-4"
            />

            <div className="flex space-x-3 mb-4">
              <button
                onClick={handleUploadDocument}
                disabled={!uploadedFile || uploading}
                className="btn btn-primary disabled:opacity-50"
              >
                {uploading ? (
                  <div className="flex items-center">
                    <LoadingSpinner size="sm" className="mr-2" />
                    Uploading...
                  </div>
                ) : (
                  'Upload Document'
                )}
              </button>
            </div>

            {documents.length > 0 && (
              <div>
                <label htmlFor="document-select" className="block text-sm font-medium text-gray-700 mb-1">
                  Or select existing document:
                </label>
                <select
                  id="document-select"
                  value={selectedDocument?.id || ''}
                  onChange={(e) => {
                    const doc = documents.find(d => d.id === parseInt(e.target.value));
                    setSelectedDocument(doc || null);
                  }}
                  className="input-field"
                >
                  <option value="">Choose a document...</option>
                  {documents.map((doc) => (
                    <option key={doc.id} value={doc.id}>
                      {doc.filename} ({doc.file_type.toUpperCase()})
                    </option>
                  ))}
                </select>
              </div>
            )}
          </div>

          {/* Assignment Parameters */}
          <div className="bg-white p-6 rounded-lg shadow-sm border border-gray-200">
            <h2 className="text-lg font-medium text-gray-900 mb-4">Assignment Parameters</h2>
            
            <div className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label htmlFor="num-questions" className="block text-sm font-medium text-gray-700 mb-1">
                    Number of Questions
                  </label>
                  <input
                    id="num-questions"
                    type="number"
                    min="1"
                    max="50"
                    value={numberOfQuestions}
                    onChange={(e) => setNumberOfQuestions(parseInt(e.target.value) || 1)}
                    className="input-field"
                  />
                </div>
                <div>
                  <label htmlFor="total-marks" className="block text-sm font-medium text-gray-700 mb-1">
                    Total Marks
                  </label>
                  <input
                    id="total-marks"
                    type="number"
                    min="10"
                    max="500"
                    value={totalMarks}
                    onChange={(e) => setTotalMarks(parseInt(e.target.value) || 10)}
                    className="input-field"
                  />
                </div>
              </div>

              <div>
                <label htmlFor="difficulty" className="block text-sm font-medium text-gray-700 mb-1">
                  Difficulty Level
                </label>
                <select
                  id="difficulty"
                  value={difficultyLevel}
                  onChange={(e) => setDifficultyLevel(e.target.value)}
                  className="input-field"
                >
                  <option value="beginner">Beginner</option>
                  <option value="intermediate">Intermediate</option>
                  <option value="advanced">Advanced</option>
                </select>
              </div>
            </div>
          </div>

          {/* Question Types */}
          <div className="bg-white p-6 rounded-lg shadow-sm border border-gray-200">
            <h2 className="text-lg font-medium text-gray-900 mb-4">Question Types</h2>
            
            <div className="space-y-2">
              {[
                { value: 'multiple_choice', label: 'Multiple Choice' },
                { value: 'short_answer', label: 'Short Answer' },
                { value: 'essay', label: 'Essay' },
                { value: 'true_false', label: 'True/False' }
              ].map((type) => (
                <label key={type.value} className="flex items-center space-x-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={questionTypes.includes(type.value)}
                    onChange={() => toggleQuestionType(type.value)}
                    className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                  />
                  <span className="text-sm text-gray-700">
                    {getQuestionTypeIcon(type.value)} {type.label}
                  </span>
                </label>
              ))}
            </div>
          </div>

          {/* Topics */}
          <div className="bg-white p-6 rounded-lg shadow-sm border border-gray-200">
            <h2 className="text-lg font-medium text-gray-900 mb-4">Topics to Cover</h2>
            
            <div className="space-y-2">
              {topics.map((topic, index) => (
                <div key={index} className="flex space-x-2">
                  <input
                    type="text"
                    value={topic}
                    onChange={(e) => handleTopicChange(index, e.target.value)}
                    placeholder="Enter topic name"
                    className="input-field flex-1"
                  />
                  {topics.length > 1 && (
                    <button
                      onClick={() => removeTopic(index)}
                      className="btn btn-secondary"
                    >
                      Remove
                    </button>
                  )}
                </div>
              ))}
              <button
                onClick={addTopic}
                className="btn btn-secondary w-full"
              >
                Add Topic
              </button>
            </div>
          </div>

          {/* Generate Button */}
          <button
            onClick={handleGenerateAssignment}
            disabled={!selectedDocument || loading}
            className="w-full btn btn-primary disabled:opacity-50"
          >
            {loading ? (
              <div className="flex items-center justify-center">
                <LoadingSpinner size="sm" className="mr-2" />
                Generating Assignment...
              </div>
            ) : (
              'Generate Assignment'
            )}
          </button>
        </div>

        {/* Right Column - Results */}
        <div className="bg-white p-6 rounded-lg shadow-sm border border-gray-200 flex flex-col h-full">
          <div className="flex items-center justify-between mb-4 flex-shrink-0">
            <h2 className="text-lg font-medium text-gray-900">Generated Assignment</h2>
          </div>
          
          {loading ? (
            <div className="flex items-center justify-center flex-1">
              <LoadingSpinner size="lg" />
            </div>
          ) : assignment ? (
            <div className="flex-1 overflow-y-auto">
              <div className="space-y-6">
                {/* Assignment Header */}
                <div className="border-l-4 border-blue-500 pl-4">
                  <h3 className="text-xl font-bold text-gray-900 mb-2">{assignment.assignment_title}</h3>
                  <div className="flex flex-wrap gap-2 mb-2">
                    <span className="px-3 py-1 rounded-full text-sm font-medium bg-blue-100 text-blue-800">
                      {assignment.total_marks} Marks
                    </span>
                    <span className={`px-3 py-1 rounded-full text-sm font-medium ${getDifficultyColor(assignment.difficulty_level)}`}>
                      {assignment.difficulty_level}
                    </span>
                    <span className="px-3 py-1 rounded-full text-sm font-medium bg-gray-100 text-gray-800">
                      {assignment.time_estimate_minutes} minutes
                    </span>
                  </div>
                  <p className="text-gray-600">{assignment.questions.length} questions</p>
                </div>

                {/* Questions */}
                <div>
                  <h4 className="text-lg font-semibold text-gray-800 mb-3">Questions</h4>
                  <div className="space-y-4">
                    {assignment.questions.map((question, index) => (
                      <div key={question.id} className="border border-gray-200 rounded-lg p-4">
                        <div className="flex items-start justify-between mb-2">
                          <div className="flex items-center space-x-2">
                            <span className="font-medium text-gray-900">Q{index + 1}</span>
                            <span className={`px-2 py-1 rounded text-xs font-medium ${getDifficultyColor(question.difficulty)}`}>
                              {question.difficulty}
                            </span>
                            <span className="px-2 py-1 rounded text-xs font-medium bg-blue-100 text-blue-800">
                              {question.marks} marks
                            </span>
                          </div>
                          <span className="text-sm text-gray-500">
                            {getQuestionTypeIcon(question.type)} {question.type.replace('_', ' ')}
                          </span>
                        </div>
                        
                        <div className="mb-2">
                          <p className="text-gray-800 font-medium">{question.question}</p>
                          {question.options && (
                            <div className="mt-2 space-y-1">
                              {question.options.map((option, optIndex) => (
                                <div key={optIndex} className="text-sm text-gray-600 ml-4">
                                  {String.fromCharCode(65 + optIndex)}) {option}
                                </div>
                              ))}
                            </div>
                          )}
                        </div>

                        <div className="text-sm text-gray-600 border-t pt-2">
                          <p><strong>Topic:</strong> {question.topic}</p>
                          <p><strong>Marking Scheme:</strong> {question.marking_scheme}</p>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Answer Key */}
                <div>
                  <h4 className="text-lg font-semibold text-gray-800 mb-3">Answer Key</h4>
                  <div className="bg-gray-50 border border-gray-200 rounded-lg p-4">
                    <div className="space-y-3">
                      {assignment.questions.map((question, index) => (
                        <div key={question.id} className="border-b border-gray-200 pb-2 last:border-b-0">
                          <p className="font-medium text-gray-900">Q{index + 1}: {question.correct_answer}</p>
                          {question.explanation && (
                            <p className="text-sm text-gray-600 mt-1">{question.explanation}</p>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>
                </div>

                {/* Marking Guide */}
                {assignment.marking_guide && (
                  <div>
                    <h4 className="text-lg font-semibold text-gray-800 mb-3">Marking Guide</h4>
                    <div className="bg-gray-50 border border-gray-200 rounded-lg p-4">
                      <p className="text-gray-700">{assignment.marking_guide}</p>
                    </div>
                  </div>
                )}
              </div>
            </div>
          ) : (
            <div className="text-center py-12 text-gray-500">
              <svg className="mx-auto h-12 w-12 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
              <p className="mt-2">Select a document and configure parameters to generate an assignment.</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default AssignmentGenerator;
