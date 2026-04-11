from faster_whisper import WhisperModel
from typing import List, Dict

# Load model once
model = WhisperModel("base", device="cpu", compute_type="int8")

def transcribe_video(video_path: str) -> List[Dict]:
    print(f"Starting transcription for {video_path}...")
    
    try:
        result = model.transcribe(
            video_path,
            beam_size=5,
            language="en"
        )
        
        # Handle both old and new faster-whisper return formats
        if isinstance(result, tuple):
            segments = result[0]
        else:
            segments = result
        
        transcript_data = []
        
        for segment in segments:
            transcript_data.append({
                "start": round(segment.start, 2),
                "end": round(segment.end, 2),
                "text": segment.text.strip()
            })
        
        print(f"Transcription completed. {len(transcript_data)} segments found.")
        return transcript_data
        
    except Exception as e:
        print(f"Transcription error: {str(e)}")
        return []

def get_transcript_text(transcript_data: List[Dict]) -> str:
    return " ".join([seg["text"] for seg in transcript_data])