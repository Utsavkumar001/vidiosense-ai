import os
import requests
from typing import List, Dict
from dotenv import load_dotenv

load_dotenv()

def chat_with_video(question: str, transcript: List[Dict]) -> str:
    
    limited_transcript = transcript[:40]
    
    context = "\n".join([
    f"[{int(seg['start']//60)}:{int(seg['start']%60):02d}] {seg['text']}"
    for seg in limited_transcript
    ])
    
    prompt = f"""You are a multilingual AI assistant analyzing a video transcript. Answer the question below.
    
CRITICAL RULE: Always respond in the SAME language as the question being asked.
- If question is in English → answer in English
- If question is in Hindi → answer in Hindi
- NEVER respond in the video's language if the question is in a different language

IMPORTANT RULES:
- Always reference specific timestamps in your answer like "At 0:23, the speaker says..."
- Format: "At MM:SS, [what happens/is said]"

-FORMATTING RULES:
- Use **bold** for key terms
- Use ## for section headings
- Use bullet points for lists
- For math equations use LaTeX: inline $x^2$ or block $$\\int_a^b f(x)dx$$
- Give real examples when explaining concepts
- Reference video timestamps in MM:SS format when relevant
- If the question is conceptual (like "explain integrals"), give a proper explanation — don't just quote the transcript


The transcript may be in any language. Answer the user's question in the SAME language they asked in.
Always reference timestamps in MM:SS format.

Transcript (format: [MM:SS] text):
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