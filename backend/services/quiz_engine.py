import os
import requests
import json
from typing import List, Dict
from dotenv import load_dotenv

load_dotenv()

def generate_quiz(transcript: List[Dict]) -> List[Dict]:
    if not transcript:
        return []
    
    context = "\n".join([
        f"[{int(seg['start']//60)}:{int(seg['start']%60):02d}] [{seg['start']:.1f}s] {seg['text']}"
        for seg in transcript[:60]  # First 60 segments only
    ])
    
    prompt = f"""Create a quiz based on this video transcript. Generate exactly 5 multiple choice questions.

Transcript with timestamps:
{context}

Return ONLY a valid JSON array (no explanation, no markdown):
[
  {{
    "question": "Question text here?",
    "options": ["A) Option 1", "B) Option 2", "C) Option 3", "D) Option 4"],
    "correct": 0,
    "explanation": "Brief explanation why this is correct",
    "timestamp": 0.0
  }}
]

CRITICAL RULES:
- correct is the index (0-3) of the correct option
- timestamp MUST be the actual seconds value from [Xs] in the transcript where this topic appears
- Example: if topic discussed at [34.5s], timestamp should be 34.5
- Questions should test understanding, not just memory
- Mix easy and hard questions
- Make wrong options plausible
- Use ACTUAL timestamps from the transcript, not 0 or 1"""

    try:
        response = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {os.environ.get('GROQ_API_KEY', '')}",
                "Content-Type": "application/json"
            },
            json={
                "model": "llama-3.1-8b-instant",
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 1500
            },
            timeout=45
        )
        
        result = response.json()
        text = result["choices"][0]["message"]["content"]
        
        print("=== RAW GROQ RESPONSE ===")
        print(text[:500])  # First 500 chars
        
        start = text.find('[')
        end = text.rfind(']') + 1
        if start == -1 or end == 0:
            return []
        
        quiz = json.loads(text[start:end])
        
        print("=== PARSED QUIZ ===")
        for i, q in enumerate(quiz):
            print(f"Q{i+1}: timestamp={q.get('timestamp', 'MISSING')}")
        
        return quiz
        
    except Exception as e:
        print(f"Quiz generation error: {str(e)}")
        return []