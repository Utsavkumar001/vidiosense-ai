import os
import requests
from typing import List, Dict
from dotenv import load_dotenv

load_dotenv()

def chat_with_video(question: str, transcript: List[Dict]) -> str:
    
    limited_transcript = transcript[:40]
    
    context = "\n".join([
        f"[{seg['start']:.1f}s] {seg['text']}"
        for seg in limited_transcript
    ])
    
    prompt = f"""You are a multilingual AI assistant analyzing a video transcript. Answer the question below.

IMPORTANT RULES:
- Always reference specific timestamps in your answer like "At 0:23, the speaker says..."
- Format: "At MM:SS, [what happens/is said]"
- Give 2-4 timestamp references when relevant
- Be concise and specific
- If something is not in the transcript, say so clearly

The transcript may be in any language. Answer the user's question in the SAME language they asked in.
Always reference timestamps in MM:SS format.

Transcript (format: [seconds] text):
{context}

Question: {question}

Answer with timestamps:"""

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