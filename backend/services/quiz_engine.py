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
        f"[{int(seg['start']//60)}:{int(seg['start']%60):02d}] {seg['text']}"
        for seg in transcript
    ])
    
    prompt = f"""Create a quiz based on this video transcript. Generate exactly 5 multiple choice questions.

Transcript:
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

Rules:
- correct is the index (0-3) of the correct option
- Questions should test understanding, not just memory
- timestamp is when this topic was discussed in the video (in seconds)
- Mix easy and hard questions
- Make wrong options plausible"""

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
        
        start = text.find('[')
        end = text.rfind(']') + 1
        if start == -1 or end == 0:
            return []
        
        return json.loads(text[start:end])
    except Exception as e:
        print(f"Quiz generation error: {str(e)}")
        return []