from typing import List, Dict
import requests
import os
from dotenv import load_dotenv

load_dotenv()

def generate_chapters(transcript: List[Dict]) -> List[Dict]:
    if not transcript:
        return []
    
    # Transcript ko chunks mein divide karo
    context = "\n".join([
        f"[{seg['start']:.1f}s] {seg['text']}"
        for seg in transcript
    ])
    
    prompt = f"""Analyze this video transcript and divide it into logical chapters/sections.

Transcript:
{context}

Return ONLY a JSON array like this (no explanation, just JSON):
[
  {{"start": 0.0, "end": 15.0, "title": "Introduction", "summary": "Brief summary here"}},
  {{"start": 15.0, "end": 45.0, "title": "Main Topic", "summary": "Brief summary here"}}
]

Rules:
- Minimum 3 chapters, maximum 8 chapters
- Titles should be short (2-4 words)
- Summary should be 1 sentence
- start and end are in seconds
- Last chapter end should be the last transcript timestamp"""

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
                "max_tokens": 1000
            },
            timeout=30
        )
        
        result = response.json()
        text = result["choices"][0]["message"]["content"]
        
        # JSON extract karo
        import json
        start = text.find('[')
        end = text.rfind(']') + 1
        if start == -1 or end == 0:
            return []
        
        chapters = json.loads(text[start:end])
        return chapters
        
    except Exception as e:
        print(f"Chapter generation error: {str(e)}")
        return []