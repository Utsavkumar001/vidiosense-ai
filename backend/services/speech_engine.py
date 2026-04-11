from faster_whisper import WhisperModel
from typing import List, Dict, Tuple

model = WhisperModel("base", device="cpu", compute_type="int8")

def transcribe_video(video_path: str) -> Tuple[List[Dict], str]:
    print(f"Starting transcription for {video_path}...")
    
    try:
        segments, info = model.transcribe(
            video_path,
            beam_size=5,
            # language="en"  ← ye line hatao, auto-detect hoga
        )
        
        detected_language = info.language          # e.g. "hi", "en", "es"
        language_prob = info.language_probability  # confidence
        print(f"Detected language: {detected_language} ({language_prob:.0%})")
        
        transcript_data = []
        for segment in list(segments):
            transcript_data.append({
                "start": round(segment.start, 2),
                "end": round(segment.end, 2),
                "text": segment.text.strip()
            })
        
        print(f"Transcription completed. {len(transcript_data)} segments found.")
        return transcript_data, detected_language
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"Transcription error: {str(e)}")
        return [], "unknown"