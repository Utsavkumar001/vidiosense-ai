import os
import requests
import json
import subprocess
from typing import List, Dict
from dotenv import load_dotenv

load_dotenv()

def translate_topic(topic: str, target_language: str) -> str:
    """Translate topic to video's language for better matching."""
    try:
        response = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {os.environ.get('GROQ_API_KEY', '')}",
                "Content-Type": "application/json"
            },
            json={
                "model": "llama-3.1-8b-instant",
                "messages": [{"role": "user", "content":
                    f"Translate this topic/term to {target_language}. Return ONLY the translation, nothing else: {topic}"}],
                "max_tokens": 50
            },
            timeout=10
        )
        result = response.json()
        return result["choices"][0]["message"]["content"].strip().strip("'\"")
    except:
        return topic

def find_topic_segments(topic: str, transcript: List[Dict], video_language: str = "en") -> List[Dict]:
    context = "\n".join([
        f"[{int(seg['start']//60)}:{int(seg['start']%60):02d}] [{seg['start']:.1f}s] {seg['text']}"
        for seg in transcript
    ])

    # Translate topic to video language for better matching
    lang_names = {
        "en": "english", "hi": "hindi", "es": "spanish", "fr": "french",
        "de": "german", "ja": "japanese", "zh": "chinese", "ar": "arabic"
    }
    video_lang_name = lang_names.get(video_language, "english")
    translated_topic = translate_topic(topic, video_lang_name)
    print(f"Topic translation: '{topic}' → '{translated_topic}' ({video_lang_name})")

    prompt = f"""Find all timestamps where "{topic}" or "{translated_topic}" is discussed in this transcript.

Transcript:
{context}

Return ONLY a valid JSON array:
[
  {{"start": 0.0, "end": 0.0, "text": "relevant text snippet"}}
]

Rules:
- start and end are in seconds (use the [Xs] values)
- Include ALL moments where this topic appears
- Group nearby segments (within 10 seconds) into one
- Minimum segment duration: 8 seconds
- Add 2 seconds buffer before and after each segment
- If topic not found, return []"""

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
        start = text.find('[')
        end = text.rfind(']') + 1
        if start == -1 or end == 0:
            return []
        return json.loads(text[start:end])
    except Exception as e:
        print(f"Topic finding error: {str(e)}")
        return []

def merge_topic_clips(video_path: str, segments: List[Dict], output_dir: str, topic: str, video_hash: str) -> str:
    os.makedirs(output_dir, exist_ok=True)
    if not segments:
        raise Exception("No segments found")

    safe_topic = "".join(c for c in topic if c.isalnum() or c == '_')[:20]
    output_path = os.path.join(output_dir, f"topic_{safe_topic}_{video_hash[:8]}.mp4")

    if len(segments) == 1:
        seg = segments[0]
        duration = max(8, seg['end'] - seg['start'])
        cmd = ["ffmpeg", "-y", "-ss", str(seg['start']), "-i", video_path,
               "-t", str(duration), "-c:v", "libx264", "-c:a", "aac",
               "-movflags", "+faststart", output_path]
        subprocess.run(cmd, capture_output=True, check=True)
    else:
        temp_files = []
        for i, seg in enumerate(segments):
            temp_path = os.path.join(output_dir, f"temp_{video_hash[:8]}_{i}.mp4")
            duration = max(8, seg['end'] - seg['start'])
            cmd = ["ffmpeg", "-y", "-ss", str(seg['start']), "-i", video_path,
                   "-t", str(duration), "-c:v", "libx264", "-c:a", "aac", temp_path]
            subprocess.run(cmd, capture_output=True, check=True)
            temp_files.append(temp_path)

        list_path = os.path.join(output_dir, f"concat_{video_hash[:8]}.txt")
        with open(list_path, 'w') as f:
            for tf in temp_files:
                f.write(f"file '{tf}'\n")

        cmd = ["ffmpeg", "-y", "-f", "concat", "-safe", "0",
               "-i", list_path, "-c", "copy", output_path]
        subprocess.run(cmd, capture_output=True, check=True)

        for tf in temp_files:
            if os.path.exists(tf): os.remove(tf)
        if os.path.exists(list_path): os.remove(list_path)

    return output_path