import subprocess
import os
from typing import Literal

def export_clip(video_path: str, timestamp: float, duration: int, output_dir: str, video_hash: str) -> str:
    """
    Export a clip from video around given timestamp
    duration: 10, 30, or 60 seconds
    Returns output file path
    """
    os.makedirs(output_dir, exist_ok=True)
    
    # Start time — thoda pehle se start karo
    start = max(0, timestamp - duration // 4)
    
    output_filename = f"clip_{video_hash}_{int(timestamp)}_{duration}s.mp4"
    output_path = os.path.join(output_dir, output_filename)
    
    # Agar already exported hai to return karo
    if os.path.exists(output_path):
        return output_path
    
    cmd = [
        "ffmpeg",
        "-ss", str(start),
        "-i", video_path,
        "-t", str(duration),
        "-c:v", "libx264",
        "-c:a", "aac",
        "-movflags", "+faststart",
        "-y",
        output_path
    ]
    
    try:
        subprocess.run(cmd, capture_output=True, check=True)
        return output_path
    except subprocess.CalledProcessError as e:
        print(f"FFmpeg error: {e.stderr.decode()}")
        raise Exception("Clip export failed")