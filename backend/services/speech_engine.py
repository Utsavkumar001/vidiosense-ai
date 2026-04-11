from faster_whisper import WhisperModel
from typing import List, Dict

model = WhisperModel("base", device="cpu", compute_type="int8")

def transcribe_video(video_path: str) -> List[Dict]:
    print(f"Starting transcription for {video_path}...")
    
    try:
        segments, info = model.transcribe(
            video_path,
            beam_size=5,
            language="en"
        )
        
        transcript_data = []
        for segment in list(segments):
            transcript_data.append({
                "start": round(segment.start, 2),
                "end": round(segment.end, 2),
                "text": segment.text.strip()
            })
        
        print(f"Transcription completed. {len(transcript_data)} segments found.")
        return transcript_data
        
    except Exception as e:
        import traceback
        traceback.print_exc()  # Full error dikhega ab
        print(f"Transcription error: {str(e)}")
        return []