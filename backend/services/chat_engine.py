from typing import List, Dict
import requests
import os
from dotenv import load_dotenv
load_dotenv()

def chat_with_video(question: str, transcript: List[Dict]) -> str:
    
    limited_transcript = transcript[:30]
    
    context = "\n".join([
        f"[{seg['start']:.1f}s] {seg['text']}"
        for seg in limited_transcript
    ])
    
    prompt = f"""Answer this question about the video based on its transcript.

Transcript:
{context}

Question: {question}

Answer concisely in 2-3 sentences."""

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
                "max_tokens": 500
            },
            timeout=30
        )
        
        result = response.json()
        
        if "error" in result:
            return f"API Error: {result['error']['message'][:100]}"
        
        return result["choices"][0]["message"]["content"]
        
    except Exception as e:
        return f"Error: {str(e)}"