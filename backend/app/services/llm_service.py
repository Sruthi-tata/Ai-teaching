from groq import Groq
from typing import List, Dict, Any, Optional
from ..config import settings
import json


class LLMService:
    """Groq LLM service (LLaMA 3)."""

    def __init__(self):
        self.client = Groq(api_key=settings.groq_api_key)

    async def generate_text(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 1024
    ) -> str:
        try:
            response = self.client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=[
                    {"role": "system", "content": "You are a helpful AI teaching assistant."},
                    {"role": "user", "content": prompt},
                ],
                temperature=temperature,
                max_tokens=max_tokens
            )
            return response.choices[0].message.content
        except Exception as e:
            raise Exception(f"Groq LLM error: {str(e)}")

    # -------------------------
    # SUMMARY
    # -------------------------
    async def generate_summary(self, content: str, topic: Optional[str] = None) -> str:
        prompt = f"""
Generate a structured academic summary.

Topic: {topic or "General"}

Content:
{content}

Include:
- Key concepts
- Important points
- Clear explanation
"""
        return await self.generate_text(prompt, temperature=0.3)

    # -------------------------
    # LECTURE PLAN (✅ FIXED)
    # -------------------------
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

        session_duration = max(1, duration_minutes // max(1, number_of_sessions))
        web_used = "true" if web_content else "false"

        prompt = f"""
You are an academic AI assistant.

PRIMARY SOURCE (DOCUMENT):
{document_content}
"""

        if web_content:
            prompt += f"""

SECONDARY SOURCE (WEB – enrichment only):
{web_content}
"""

        prompt += f"""

TASK:
Generate a {difficulty.lower()} level academic lecture plan.

Topic: "{topic}"
Target Audience: {target_audience or "General"}
Total Duration: {duration_minutes} minutes
Number of Sessions: {number_of_sessions}

RULES:
- Document is the primary source
- Web content only for enrichment
- NO hallucination
- Academic and structured

OUTPUT FORMAT (STRICT JSON ONLY):

{{
  "title": "{topic}",
  "learning_objectives": [
    "Objective 1",
    "Objective 2",
    "Objective 3"
  ],
  "prerequisites": [
    "Prerequisite 1",
    "Prerequisite 2"
  ],
  "sessions": [
    {{
      "session_number": 1,
      "title": "Session Title",
      "duration_minutes": {session_duration},
      "topics": ["Topic A", "Topic B"],
      "activities": ["Lecture", "Discussion"],
      "key_points": ["Key point 1", "Key point 2"]
    }}
  ],
  "teaching_methodology": "Description of teaching approach",
  "student_activities": [
    "Activity 1",
    "Activity 2"
  ],
  "assignments": [
    "Assignment 1",
    "Assignment 2"
  ],
  "references": {{
    "document": true,
    "web": {web_used}
  }}
}}

DO NOT add explanations outside JSON.
"""

        response = await self.generate_text(prompt, temperature=0.3, max_tokens=2000)

        try:
            if "```json" in response:
                json_str = response.split("```json")[1].split("```")[0].strip()
            else:
                json_str = response[response.find("{"):response.rfind("}") + 1]

            return json.loads(json_str)

        except Exception:
            # Fallback (SAFE)
            return {
                "title": f"Lecture Plan for {topic}",
                "learning_objectives": [f"Understand core concepts of {topic}"],
                "prerequisites": ["Basic background knowledge"],
                "sessions": [
                    {
                        "session_number": 1,
                        "title": f"Introduction to {topic}",
                        "duration_minutes": duration_minutes,
                        "topics": [topic],
                        "activities": ["Lecture"],
                        "key_points": ["Core ideas"]
                    }
                ],
                "teaching_methodology": "Interactive lecture",
                "student_activities": ["Discussion"],
                "assignments": [f"Practice exercises on {topic}"],
                "references": {
                    "document": True,
                    "web": False
                }
            }

    # -------------------------
    # QUESTIONS
    # -------------------------
    async def generate_questions(
        self,
        document_content: str,
        web_content: str,
        topic: str,
        difficulty: str,
        number_of_questions: int
    ) -> List[Dict[str, Any]]:

        prompt = f"""
Generate {number_of_questions} {difficulty.lower()} level academic Q&A.

Topic (STRICT):
"{topic}"

Document Content:
{document_content}

Web Content (optional):
{web_content}

OUTPUT FORMAT (JSON ONLY):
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

        try:
            json_str = response[response.find("["):response.rfind("]") + 1]
            return json.loads(json_str)
        except Exception:
            return []

    # -------------------------
    # FLASHCARDS
    # -------------------------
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

Topic:
"{topic}"

Document:
{document_content}

Web:
{web_content}

OUTPUT FORMAT (JSON ONLY):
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

        try:
            json_str = response[response.find("["):response.rfind("]") + 1]
            return json.loads(json_str)
        except Exception:
            return []


# Global instance
llm_service = LLMService()
