import os
import requests
import json
from typing import List, Dict
from dotenv import load_dotenv

load_dotenv()

def generate_video_brief(transcript: List[Dict]) -> Dict:
    if not transcript:
        return {}
    
    context = "\n".join([
        f"[{seg['start']:.1f}s] {seg['text']}"
        for seg in transcript[:50]
    ])
    
    prompt = f"""Analyze this video transcript and generate a structured brief.

Transcript:
{context}

Return ONLY a valid JSON object (no explanation, no markdown, just JSON):
{{
  "topic": "One line describing what this video is about",
  "type": "Educational/Motivational/Tutorial/Documentary/Entertainment",
  "main_insight": "The single most important takeaway from this video in one sentence",
  "key_moments": [
    {{"timestamp": 0.0, "moment": "What happens at this timestamp"}},
    {{"timestamp": 0.0, "moment": "What happens at this timestamp"}},
    {{"timestamp": 0.0, "moment": "What happens at this timestamp"}}
  ],
  "tags": ["tag1", "tag2", "tag3", "tag4", "tag5"],
  "sentiment": "Motivational/Educational/Informational/Entertaining",
  "difficulty": "Beginner/Intermediate/Advanced"
}}

Rules:
- key_moments should be the 3 most important timestamps from the transcript
- tags should be relevant keywords (no #, just words)
- Be specific and accurate based on the transcript content"""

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
                "max_tokens": 800
            },
            timeout=30
        )
        
        result = response.json()
        text = result["choices"][0]["message"]["content"]
        
        start = text.find('{')
        end = text.rfind('}') + 1
        if start == -1 or end == 0:
            return {}
        
        brief = json.loads(text[start:end])
        return brief
        
    except Exception as e:
        print(f"Brief generation error: {str(e)}")
        return {}