from groq import Groq
from typing import List, Dict, Any, Optional
import json
from ..config import settings


class LLMService:
    """Groq LLM service using LLaMA 3."""

    def __init__(self):
        self.client = Groq(api_key=settings.groq_api_key)

    # --------------------------------------------------
    # Generic LLM call
    # --------------------------------------------------

    async def generate_text(
        self,
        prompt: str,
        temperature: float = 0.3,
        max_tokens: int = 1024
    ) -> str:

        try:
            response = self.client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=[
                    {
                        "role": "system",
                        "content": "You are an academic AI teaching assistant. Always return structured responses when requested."
                    },
                    {"role": "user", "content": prompt}
                ],
                temperature=temperature,
                max_tokens=max_tokens
            )

            return response.choices[0].message.content

        except Exception as e:
            raise Exception(f"Groq LLM error: {str(e)}")

    # --------------------------------------------------
    # Helper: Extract JSON safely
    # --------------------------------------------------

    def extract_json(self, response: str):

        try:

            if "```json" in response:
                json_str = response.split("```json")[1].split("```")[0].strip()

            elif "{" in response:
                start = response.find("{")
                end = response.rfind("}") + 1
                json_str = response[start:end]

            else:
                json_str = response

            return json.loads(json_str)

        except Exception:
            return None

    # --------------------------------------------------
    # SUMMARY GENERATION
    # --------------------------------------------------

    async def generate_summary(self, content: str, topic: Optional[str] = None):

        if topic:
            prompt = f"""
Generate an academic summary focused on the topic: {topic}

CONTENT:
{content}

Include:
- Key concepts
- Important explanations
- Structured bullet points
"""

        else:
            prompt = f"""
Generate an academic summary.

CONTENT:
{content}

Include:
- Key concepts
- Important explanations
"""

        return await self.generate_text(prompt, temperature=0.3)

    # --------------------------------------------------
    # QUESTION ANSWER GENERATION
    # --------------------------------------------------

    async def generate_questions(
        self,
        document_content: str,
        web_content: str,
        topic: str,
        difficulty: str,
        number_of_questions: int
    ) -> List[Dict[str, Any]]:

        prompt = f"""
You are an academic AI assistant.

PRIMARY SOURCE:
{document_content}

WEB SOURCE (SECONDARY):
{web_content}

Generate {number_of_questions} {difficulty} questions strictly about:

"{topic}"

Rules:
- Stay within the topic
- Do not hallucinate
- Use document as primary source

OUTPUT JSON:

[
  {{
    "question": "...",
    "answer": "...",
    "difficulty": "{difficulty}",
    "source": "document | web"
  }}
]
"""

        response = await self.generate_text(prompt, temperature=0.3)

        questions = self.extract_json(response)

        if questions:
            return questions[:number_of_questions]

        return [{
            "question": "Unable to generate questions",
            "answer": "Please try again.",
            "difficulty": difficulty,
            "source": "document"
        }]

    # --------------------------------------------------
    # FLASHCARD GENERATION
    # --------------------------------------------------

    async def generate_flashcards(
        self,
        document_content: str,
        web_content: str,
        topic: str,
        difficulty: str,
        number_of_flashcards: int
    ) -> List[Dict[str, Any]]:

        prompt = f"""
Generate EXACTLY {number_of_flashcards} flashcards.

TOPIC:
{topic}

PRIMARY SOURCE:
{document_content}

WEB SOURCE:
{web_content}

Rules:
- Stay strictly within the topic
- Use document first
- Use web only if necessary
- No hallucination

FORMAT:

[
 {{
   "question": "...",
   "answer": "...",
   "difficulty": "{difficulty}",
   "source": "document | web"
 }}
]
"""

        response = await self.generate_text(prompt, temperature=0.3)

        flashcards = self.extract_json(response)

        if flashcards:
            return flashcards[:number_of_flashcards]

        return [{
            "question": "Flashcard generation failed",
            "answer": "Please retry",
            "difficulty": difficulty,
            "source": "document"
        }]

    # --------------------------------------------------
    # LECTURE PLAN GENERATION
    # --------------------------------------------------

    async def generate_lecture_plan(
        self,
        document_content: str,
        web_content: str,
        topic: str,
        difficulty: str,
        target_audience: Optional[str],
        duration_minutes: int,
        number_of_sessions: int
    ) -> Dict[str, Any]:

        prompt = f"""
You are an academic lecture planner.

TOPIC:
{topic}

PRIMARY SOURCE:
{document_content}

WEB SOURCE:
{web_content}

Create a structured lecture plan.

Duration: {duration_minutes} minutes
Sessions: {number_of_sessions}
Difficulty: {difficulty}

OUTPUT JSON:

{{
"title": "Lecture title",
"learning_objectives": [],
"prerequisites": [],
"sessions":[
{{
"session_number":1,
"title":"Session title",
"duration_minutes":{duration_minutes // max(number_of_sessions,1)},
"topics":[],
"activities":[],
"key_points":[]
}}
],
"teaching_methodology":"",
"student_activities":[],
"assignments":[],
"references":{{
"document":true,
"web":true
}}
}}
"""

        response = await self.generate_text(prompt, temperature=0.3)

        lecture_plan = self.extract_json(response)

        if lecture_plan:
            return lecture_plan

        return {
            "title": f"Lecture Plan for {topic}",
            "learning_objectives": [f"Understand {topic}"],
            "prerequisites": [],
            "sessions": [],
            "teaching_methodology": "",
            "student_activities": [],
            "assignments": [],
            "references": {"document": True, "web": False}
        }

    # --------------------------------------------------
    # CONTENT GAP DETECTION (SIMPLIFIED)
    # --------------------------------------------------

    async def detect_content_gaps(
        self,
        document_content: str,
        web_content: str,
        reference_syllabus: str,
        difficulty: Optional[str] = None
    ) -> Dict[str, Any]:
        """Simplified content gap detection without web search complexity."""

        prompt = f"""
You are an expert academic curriculum analyst with expertise in content analysis and curriculum design.

DOCUMENT CONTENT:
{document_content}

REFERENCE SYLLABUS:
{reference_syllabus}

DIFFICULTY LEVEL: {difficulty or 'Not specified'}

CRITICAL INSTRUCTIONS:
1. Be extremely thorough and precise in your analysis
2. Carefully examine EVERY topic mentioned in the syllabus
3. Provide specific evidence from the document for each assessment
4. Do not make assumptions or generalizations
5. If a topic is mentioned but not covered well, classify it as "weakly_covered"
6. If a topic is completely absent, classify it as "missing"

ANALYSIS METHODOLOGY:
- Extract ALL topics from the syllabus first
- For each topic, search the document content thoroughly
- Determine if the topic is: well covered, weakly covered, or missing
- Provide specific evidence for well-covered topics
- Identify specific issues for weakly-covered topics
- Suggest concrete additions for missing topics

OUTPUT FORMAT (VALID JSON ONLY):
{{
  "summary": "Detailed assessment of how well the document covers syllabus requirements",
  "coverage_score": "precise percentage (e.g., 65%, 80%, 100%)",
  "topics": {{
    "well_covered": [
      {{
        "topic": "Exact topic name from syllabus",
        "evidence": "Specific location and content in document that covers this topic comprehensively"
      }}
    ],
    "weakly_covered": [
      {{
        "topic": "Exact topic name from syllabus", 
        "issue": "Specific reason why coverage is insufficient (too brief, lacks depth, missing key aspects)",
        "recommendation": "Specific content needed to make this topic well-covered"
      }}
    ],
    "missing": [
      {{
        "topic": "Exact topic name from syllabus",
        "recommendation": "Specific content that should be added to cover this topic completely"
      }}
    ]
  }},
  "recommendations": [
    "Specific actionable suggestions to improve document completeness and alignment with syllabus"
  ],
  "sources_used": {{
    "document": true,
    "web": false
  }}
}}

ACCURACY REQUIREMENTS:
- Coverage score must reflect actual percentage of syllabus topics covered
- Each topic from syllabus must appear in exactly one category
- Evidence must be specific and verifiable
- Recommendations must be practical and actionable

EXAMPLE OF HIGH-QUALITY ANALYSIS:
Syllabus: "Machine Learning, Neural Networks, Deep Learning"
Document covers ML well, mentions NN briefly, no Deep Learning content

Output:
{{
  "summary": "Document covers Machine Learning comprehensively, Neural Networks only superficially, and lacks Deep Learning entirely",
  "coverage_score": "33%",
  "topics": {{
    "well_covered": [
      {{
        "topic": "Machine Learning",
        "evidence": "Chapters 2-4 provide comprehensive coverage including algorithms, types, and practical applications"
      }}
    ],
    "weakly_covered": [
      {{
        "topic": "Neural Networks",
        "issue": "Only mentioned briefly in chapter 5 without detailed explanation or examples",
        "recommendation": "Add comprehensive section covering neural network architectures, training methods, and applications"
      }}
    ],
    "missing": [
      {{
        "topic": "Deep Learning",
        "recommendation": "Add dedicated chapters on deep learning architectures, CNNs, RNNs, and modern applications"
      }}
    ]
  }},
  "recommendations": [
    "Expand Neural Networks section with detailed explanations and examples",
    "Add comprehensive Deep Learning coverage with practical implementations",
    "Include more hands-on exercises and real-world applications"
  ],
  "sources_used": {{
    "document": true,
    "web": false
  }}
}}
"""

        response = await self.generate_text(prompt, temperature=0.3, max_tokens=2000)

        try:
            print(f"LLM Response: {response}")  # Debug log
            
            if "```json" in response:
                json_str = response.split("```json")[1].split("```")[0].strip()
            elif "{" in response and "}" in response:
                start = response.find("{")
                end = response.rfind("}") + 1
                json_str = response[start:end]
            else:
                json_str = response

            print(f"Extracted JSON: {json_str}")  # Debug log
            content_analysis = json.loads(json_str)
            print(f"Parsed Analysis: {content_analysis}")  # Debug log

            # Ensure required structure
            if "topics" not in content_analysis:
                content_analysis["topics"] = {
                    "well_covered": [],
                    "weakly_covered": [],
                    "missing": []
                }
            if "recommendations" not in content_analysis:
                content_analysis["recommendations"] = []
            if "sources_used" not in content_analysis:
                content_analysis["sources_used"] = {"document": True, "web": False}

            return content_analysis

        except Exception as e:
            print(f"JSON Parsing Error: {e}")  # Debug log
            # Fallback response
            return {
                "summary": "Unable to perform detailed content gap analysis",
                "coverage_score": "Unknown",
                "topics": {
                    "well_covered": [],
                    "weakly_covered": [],
                    "missing": []
                },
                "recommendations": ["Please try again with clearer syllabus content"],
                "sources_used": {
                    "document": True,
                    "web": False
                }
            }


# --------------------------------------------------
    # DOCUMENT COMPARISON
    # --------------------------------------------------

    async def compare_documents(
        self,
        document_a_content: str,
        document_b_content: str,
        document_a_title: str,
        document_b_title: str,
        focus_areas: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Compare two documents to identify similarities, differences, and content relationships."""

        focus_instruction = ""
        if focus_areas:
            focus_instruction = f"\nFocus Areas: {', '.join(focus_areas)}\nPay special attention to these areas in your comparison."

        prompt = f"""
You are an expert document analyst with expertise in content comparison and academic analysis.

DOCUMENT A: {document_a_title}
{document_a_content}

DOCUMENT B: {document_b_title}
{document_b_content}

{focus_instruction}

TASK:
Perform a comprehensive comparison of these two documents to identify similarities, differences, and content relationships.

ANALYSIS METHODOLOGY:
1. Extract all major topics and themes from both documents
2. Identify shared topics that appear in both documents
3. Find topics unique to Document A
4. Find topics unique to Document B
5. Assess coverage depth for shared topics in each document
6. Calculate overall similarity score based on content overlap
7. Provide actionable recommendations

COMPARISON CRITERIA:
- Topic similarity: How much content overlaps
- Coverage depth: How well each document covers shared topics
- Unique value: What each document contributes uniquely
- Complementarity: How well documents complement each other

OUTPUT FORMAT (VALID JSON ONLY):
{{
  "comparison_summary": "Detailed assessment of document similarity and differences",
  "similarity_score": "percentage estimate (e.g., 65%, 80%, 100%)",
  "shared_topics": [
    {{
      "topic": "Topic name",
      "doc_a_coverage": "How well Document A covers this topic (brief/moderate/comprehensive)",
      "doc_b_coverage": "How well Document B covers this topic (brief/moderate/comprehensive)",
      "similarity": "How similar the coverage is between documents"
    }}
  ],
  "unique_to_doc_a": [
    {{
      "topic": "Topic name",
      "content": "Brief description of the unique content",
      "recommendation": "Why Document B should include this content"
    }}
  ],
  "unique_to_doc_b": [
    {{
      "topic": "Topic name", 
      "content": "Brief description of the unique content",
      "recommendation": "Why Document A should include this content"
    }}
  ],
  "recommendations": [
    "Specific suggestions to improve both documents or combine their strengths"
  ]
}}

ACCURACY REQUIREMENTS:
- Similarity score must reflect actual content overlap
- Each topic must be clearly categorized
- Recommendations must be practical and actionable
- Focus on providing value through comparison

EXAMPLE OF HIGH-QUALITY COMPARISON:
Document A: Covers ML algorithms and math
Document B: Covers ML applications and case studies

Output:
{{
  "comparison_summary": "Document A provides theoretical foundation while Document B offers practical applications",
  "similarity_score": "45%",
  "shared_topics": [
    {{
      "topic": "Machine Learning",
      "doc_a_coverage": "comprehensive theoretical coverage including algorithms and mathematics",
      "doc_b_coverage": "moderate coverage focusing on practical applications",
      "similarity": "complementary - theory vs practice"
    }}
  ],
  "unique_to_doc_a": [
    {{
      "topic": "Mathematical Foundations",
      "content": "Detailed mathematical derivations and proofs",
      "recommendation": "Document B should include mathematical background for completeness"
    }}
  ],
  "unique_to_doc_b": [
    {{
      "topic": "Real-world Case Studies",
      "content": "Industry applications and practical examples",
      "recommendation": "Document A should include practical applications to balance theory"
    }}
  ],
  "recommendations": [
    "Combine both documents for comprehensive ML education",
    "Document A should add practical examples",
    "Document B should include theoretical foundations"
  ]
}}
"""

        response = await self.generate_text(prompt, temperature=0.3, max_tokens=2000)

        try:
            print(f"Document Comparison LLM Response: {response}")  # Debug log
            
            if "```json" in response:
                json_str = response.split("```json")[1].split("```")[0].strip()
            elif "{" in response and "}" in response:
                start = response.find("{")
                end = response.rfind("}") + 1
                json_str = response[start:end]
            else:
                json_str = response

            print(f"Extracted Comparison JSON: {json_str}")  # Debug log
            comparison = json.loads(json_str)
            print(f"Parsed Comparison: {comparison}")  # Debug log

            # Ensure required structure
            if "shared_topics" not in comparison:
                comparison["shared_topics"] = []
            if "unique_to_doc_a" not in comparison:
                comparison["unique_to_doc_a"] = []
            if "unique_to_doc_b" not in comparison:
                comparison["unique_to_doc_b"] = []
            if "recommendations" not in comparison:
                comparison["recommendations"] = []

            return comparison

        except Exception as e:
            print(f"Document Comparison JSON Parsing Error: {e}")  # Debug log
            # Fallback response
            return {
                "comparison_summary": "Unable to perform detailed document comparison",
                "similarity_score": "Unknown",
                "shared_topics": [],
                "unique_to_doc_a": [],
                "unique_to_doc_b": [],
                "recommendations": ["Please try again with clearer document content"]
            }


# --------------------------------------------------
    # ASSIGNMENT GENERATOR
    # --------------------------------------------------

    async def generate_assignment(
        self,
        document_content: str,
        document_title: str,
        number_of_questions: int,
        total_marks: int,
        difficulty_level: str,
        question_types: List[str],
        topics: List[str]
    ) -> Dict[str, Any]:
        """Generate assignment questions based on document content."""

        topics_text = ", ".join(topics) if topics else "all topics in the document"
        question_types_text = ", ".join(question_types)
        marks_per_question = total_marks // number_of_questions

        prompt = f"""
You are an expert educational content designer with expertise in creating high-quality assessment questions.

DOCUMENT: {document_title}
{document_content}

ASSIGNMENT PARAMETERS:
- Number of Questions: {number_of_questions}
- Total Marks: {total_marks}
- Difficulty Level: {difficulty_level}
- Question Types: {question_types_text}
- Focus Topics: {topics_text}
- Approximate Marks per Question: {marks_per_question}

TASK:
Generate a comprehensive assignment with {number_of_questions} questions worth {total_marks} total marks.

REQUIREMENTS:
1. Cover all specified topics: {topics_text}
2. Use only the requested question types: {question_types_text}
3. Maintain {difficulty_level} difficulty level throughout
4. Distribute marks appropriately across questions
5. Ensure all questions are answerable from the document content
6. Include correct answers and marking schemes

QUESTION TYPES GUIDELINES:
- Multiple Choice: 4 options, clear correct answer
- Short Answer: Brief responses (2-3 sentences)
- Essay: Detailed responses (1-2 paragraphs)
- True/False: Clear true or false statements

DIFFICULTY LEVELS:
- Beginner: Basic concepts, definitions, simple recall
- Intermediate: Applications, explanations, comparisons
- Advanced: Analysis, synthesis, evaluation, problem-solving

OUTPUT FORMAT (VALID JSON ONLY):
{{
  "assignment_title": "Descriptive assignment title",
  "total_marks": {total_marks},
  "difficulty_level": "{difficulty_level}",
  "time_estimate_minutes": "estimated completion time",
  "questions": [
    {{
      "id": 1,
      "type": "multiple_choice|short_answer|essay|true_false",
      "difficulty": "{difficulty_level}",
      "marks": {marks_per_question},
      "topic": "Topic name",
      "question": "Complete question text",
      "options": ["Option A", "Option B", "Option C", "Option D"],
      "correct_answer": "Correct answer",
      "explanation": "Brief explanation of the answer",
      "marking_scheme": "How marks are allocated"
    }}
  ],
  "answer_key": "Complete answer key with explanations",
  "marking_guide": "General marking instructions"
}}

ACCURACY REQUIREMENTS:
- All questions must be based on document content
- Questions must match the specified difficulty level
- Total marks must equal exactly {total_marks}
- Each question type must follow its format
- Topics must be covered comprehensively

EXAMPLE OF HIGH-QUALITY QUESTION:
For a document about Machine Learning:

{{
  "id": 1,
  "type": "multiple_choice",
  "difficulty": "intermediate",
  "marks": 5,
  "topic": "Supervised Learning",
  "question": "Which of the following best describes supervised learning?",
  "options": [
    "Learning without labeled examples",
    "Learning from labeled input-output pairs",
    "Learning by discovering patterns",
    "Learning through reinforcement"
  ],
  "correct_answer": "Learning from labeled input-output pairs",
  "explanation": "Supervised learning uses labeled training data to learn input-output mappings",
  "marking_scheme": "5 marks for correct selection"
}}
"""

        response = await self.generate_text(prompt, temperature=0.3, max_tokens=3000)

        try:
            print(f"Assignment Generator LLM Response: {response}")  # Debug log
            
            if "```json" in response:
                json_str = response.split("```json")[1].split("```")[0].strip()
            elif "{" in response and "}" in response:
                start = response.find("{")
                end = response.rfind("}") + 1
                json_str = response[start:end]
            else:
                json_str = response

            print(f"Extracted Assignment JSON: {json_str}")  # Debug log
            assignment = json.loads(json_str)
            print(f"Parsed Assignment: {assignment}")  # Debug log

            # Ensure required structure
            if "questions" not in assignment:
                assignment["questions"] = []
            if "answer_key" not in assignment:
                assignment["answer_key"] = ""
            if "marking_guide" not in assignment:
                assignment["marking_guide"] = ""

            return assignment

        except Exception as e:
            print(f"Assignment Generator JSON Parsing Error: {e}")  # Debug log
            # Fallback response
            return {
                "assignment_title": f"Assignment based on {document_title}",
                "total_marks": total_marks,
                "difficulty_level": difficulty_level,
                "time_estimate_minutes": "60",
                "questions": [],
                "answer_key": "Unable to generate questions",
                "marking_guide": "Please try again with clearer document content"
            }


# --------------------------------------------------
# Global instance
# --------------------------------------------------

llm_service = LLMService()