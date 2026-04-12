import os
import requests
import json
import subprocess
from typing import List, Dict
from dotenv import load_dotenv

load_dotenv()

def find_topic_segments(topic: str, transcript: List[Dict], video_language: str = "en") -> List[Dict]:
    """Find all segments where topic is discussed. Topic already translated hona chahiye."""
    
    context = "\n".join([
        f"[{int(seg['start']//60)}:{int(seg['start']%60):02d}] [{seg['start']:.1f}s] {seg['text']}"
        for seg in transcript
    ])

    # Translation REMOVE karo — routes.py already kar raha hai
    print(f"Searching for topic: '{topic}' in {video_language} video")

    prompt = f"""Find all timestamps where "{topic}" is discussed in this transcript.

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
        
        segments = json.loads(text[start:end])
        print(f"Found {len(segments)} segments for topic '{topic}'")
        return segments
        
    except Exception as e:
        print(f"Topic finding error: {str(e)}")
        return []

def merge_topic_clips(video_path: str, segments: List[Dict], output_dir: str, topic: str, video_hash: str) -> str:
    """Merge multiple clips into one video."""
    
    os.makedirs(output_dir, exist_ok=True)
    
    if not segments:
        raise Exception("No segments found")

    # Safe filename
    safe_topic = "".join(c for c in topic if c.isalnum() or c == '_')[:20]
    output_path = os.path.join(output_dir, f"topic_{safe_topic}_{video_hash[:8]}.mp4")
    
    # Windows path fix
    video_path = os.path.abspath(video_path).replace('\\', '/')
    output_path = os.path.abspath(output_path).replace('\\', '/')

    if len(segments) == 1:
        # Single segment — direct extract
        seg = segments[0]
        duration = max(8, seg['end'] - seg['start'])
        
        cmd = [
            "ffmpeg", "-y",
            "-ss", str(seg['start']),
            "-i", video_path,
            "-t", str(duration),
            "-c:v", "libx264",
            "-preset", "ultrafast",
            "-c:a", "aac",
            "-movflags", "+faststart",
            output_path
        ]
        
        print(f"Extracting single clip: {seg['start']:.1f}s - {seg['end']:.1f}s")
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode != 0:
            print(f"FFmpeg error: {result.stderr}")
            raise Exception(f"FFmpeg failed: {result.stderr[:200]}")
        
    else:
        # Multiple segments — extract each, then concat
        temp_files = []
        
        for i, seg in enumerate(segments):
            temp_path = os.path.join(output_dir, f"temp_{video_hash[:8]}_{i}.mp4")
            temp_path = os.path.abspath(temp_path).replace('\\', '/')
            
            duration = max(8, seg['end'] - seg['start'])
            
            cmd = [
                "ffmpeg", "-y",
                "-ss", str(seg['start']),
                "-i", video_path,
                "-t", str(duration),
                "-c:v", "libx264",
                "-preset", "ultrafast",
                "-c:a", "aac",
                temp_path
            ]
            
            print(f"Extracting segment {i+1}/{len(segments)}: {seg['start']:.1f}s")
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode != 0:
                print(f"FFmpeg error on segment {i}: {result.stderr}")
                # Cleanup
                for tf in temp_files:
                    if os.path.exists(tf): os.remove(tf)
                raise Exception(f"Segment extraction failed: {result.stderr[:200]}")
            
            temp_files.append(temp_path)

        # Concat list file
        list_path = os.path.join(output_dir, f"concat_{video_hash[:8]}.txt")
        list_path = os.path.abspath(list_path)
        
        with open(list_path, 'w') as f:
            for tf in temp_files:
                # Windows — absolute paths use karo concat file mein
                f.write(f"file '{tf}'\n")

        # Merge all clips
        cmd = [
            "ffmpeg", "-y",
            "-f", "concat",
            "-safe", "0",
            "-i", list_path,
            "-c", "copy",
            output_path
        ]
        
        print(f"Merging {len(temp_files)} clips...")
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode != 0:
            print(f"FFmpeg concat error: {result.stderr}")
            # Cleanup
            for tf in temp_files:
                if os.path.exists(tf): os.remove(tf)
            if os.path.exists(list_path): os.remove(list_path)
            raise Exception(f"Merge failed: {result.stderr[:200]}")

        # Cleanup temp files
        for tf in temp_files:
            if os.path.exists(tf): 
                os.remove(tf)
        
        if os.path.exists(list_path): 
            os.remove(list_path)

    print(f"Topic clip saved: {output_path}")
    return output_path