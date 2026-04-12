import os
import requests
import json
from typing import List, Dict
from dotenv import load_dotenv

load_dotenv()

def generate_smart_notes(transcript: List[Dict]) -> str:
    if not transcript:
        return ""
    
    context = "\n".join([
        f"[{int(seg['start']//60)}:{int(seg['start']%60):02d}] {seg['text']}"
        for seg in transcript
    ])
    
    prompt = f"""You are an expert study notes creator. Convert this video transcript into beautiful, structured study notes.

Transcript:
{context}

Create comprehensive study notes with:
- ## Main topic heading
- ### Sub-topic headings for each concept
- **Bold** for key terms and important concepts
- Bullet points for lists
- LaTeX math for ALL equations and variables: inline $x$, $p$, $q$ or block $$z = px + qy + f(x,y,q)$$
- NEVER use backticks for math variables — always use LaTeX $ $ instead
- > Blockquotes for important quotes with timestamps
- Numbered steps for processes
- A "## Key Takeaways" section at the end

IMPORTANT: 
- Math variables like p, q, x, y, z MUST be written as $p$, $q$, $x$, $y$, $z$
- Equations MUST use LaTeX: $z = px + qy + fq$ not code blocks
- Only use backticks for actual programming code

Make it thorough, well-organized. Include timestamps like (1:23) for specific moments."""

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
                "max_tokens": 2000
            },
            timeout=45
        )
        result = response.json()
        return result["choices"][0]["message"]["content"]
    except Exception as e:
        print(f"Notes generation error: {str(e)}")
        return ""