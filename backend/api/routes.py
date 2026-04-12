from fastapi import APIRouter, UploadFile, File, BackgroundTasks, HTTPException
from fastapi.responses import FileResponse
from services.video_processor import VideoProcessor
from services.speech_engine import transcribe_video
from services.search_engine import VideoSearchEngine
from services.chat_engine import chat_with_video
from services.ocr_engine import extract_text_from_frames
from services.clip_engine import CLIPSearchEngine
import os
import hashlib
import shutil
import json
import requests
from services.chapter_engine import generate_chapters
from services.brief_engine import generate_video_brief
from services.clip_exporter import export_clip
from dotenv import load_dotenv
from services.notes_engine import generate_smart_notes
from services.quiz_engine import generate_quiz
from services.topic_merger import find_topic_segments, merge_topic_clips

load_dotenv()

router = APIRouter()

video_processor = VideoProcessor()
search_engine = VideoSearchEngine()
clip_engine = CLIPSearchEngine()
video_metadata = {}

def get_file_hash(file_path: str) -> str:
    hash_md5 = hashlib.md5()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hash_md5.update(chunk)
    return hash_md5.hexdigest()

def translate_query(query: str, target_language: str) -> str:
    """Translate search query to target language using Groq."""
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
                    f"Translate this search query to {target_language}. Return ONLY the translated query, nothing else, no quotes: {query}"}],
                "max_tokens": 50
            },
            timeout=10
        )
        result = response.json()
        translated = result["choices"][0]["message"]["content"].strip().strip("'\"")
        print(f"Query translation: '{query}' → '{translated}' ({target_language})")
        return translated
    except Exception as e:
        print(f"Translation failed, using original query: {e}")
        return query  # fallback — original query use karo

LANGUAGE_NAMES = {
    "en": "english", "hi": "hindi", "es": "spanish", "fr": "french",
    "de": "german", "ja": "japanese", "zh": "chinese", "ar": "arabic",
    "pt": "portuguese", "ru": "russian", "ko": "korean", "it": "italian"
}

async def process_video_task(file_path: str, video_hash: str):
    try:
        print(f"Extracting frames for {video_hash}...")
        frames_data = video_processor.extract_frames_with_metadata(file_path, video_hash)
        
        print(f"Transcribing audio for {video_hash}...")
        transcript, detected_language = transcribe_video(file_path)
        video_metadata[video_hash]["language"] = detected_language
        
        print(f"Extracting text from frames for {video_hash}...")
        ocr_data = extract_text_from_frames(frames_data)
        
        print(f"Indexing data for {video_hash}...")
        search_engine.add_segments(transcript, video_hash)
        search_engine.add_ocr_data(ocr_data, video_hash)
        search_engine.save_index(video_hash)
        
        print(f"CLIP indexing frames for {video_hash}...")
        clip_engine.index_frames(frames_data, video_hash)
        clip_engine.save(video_hash)
        
        os.makedirs("data/indexed_data", exist_ok=True)
        with open(f"data/indexed_data/{video_hash}.transcript", "w") as f:
            json.dump(transcript, f)
        
        # Language bhi save karo file mein taaki cached load pe bhi pata ho
        with open(f"data/indexed_data/{video_hash}.lang", "w") as f:
            f.write(detected_language)
        
        video_metadata[video_hash] = {
            "file_path": file_path,
            "transcript": transcript,
            "language": detected_language,
            "frames": len(frames_data),
            "status": "completed"
        }
        
        print(f"Processing completed for {video_hash} | Language: {detected_language}")
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        video_metadata[video_hash] = {
            "status": "failed",
            "error": str(e)
        }

@router.post("/upload-video")
async def upload_video(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...)
):
    try:
        if not file.filename.endswith(('.mp4', '.avi', '.mov', '.mkv')):
            raise HTTPException(400, "Invalid file type. Upload MP4, AVI, MOV, or MKV")
        
        os.makedirs("../sample_videos", exist_ok=True)
        file_path = f"../sample_videos/{file.filename}"
        
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        video_hash = get_file_hash(file_path)
        
        if os.path.exists(f"data/indexed_data/{video_hash}.index"):
            search_engine.load_index(video_hash)
            clip_engine.load(video_hash)
            
            transcript = []
            transcript_path = f"data/indexed_data/{video_hash}.transcript"
            if os.path.exists(transcript_path):
                with open(transcript_path, "r") as f:
                    transcript = json.load(f)
            
            # Saved language file se load karo, warna default "en"
            saved_lang = "en"
            lang_path = f"data/indexed_data/{video_hash}.lang"
            if os.path.exists(lang_path):
                with open(lang_path, "r") as f:
                    saved_lang = f.read().strip()
            
            video_metadata[video_hash] = {
                "file_path": file_path,
                "transcript": transcript,
                "language": saved_lang,
                "frames": 0,
                "status": "completed"
            }
            
            print(f"Loaded existing index for {video_hash}, language: {saved_lang}, transcript segments: {len(transcript)}")
            
            return {
                "message": "Video already processed",
                "video_hash": video_hash,
                "status": "ready"
            }
        
        video_metadata[video_hash] = {
            "file_path": file_path,
            "status": "processing"
        }
        
        background_tasks.add_task(process_video_task, file_path, video_hash)
        
        return {
            "message": "Video upload successful. Processing started.",
            "video_hash": video_hash,
            "status": "processing"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"Upload failed: {str(e)}")

@router.get("/video-status/{video_hash}")
def get_video_status(video_hash: str):
    if video_hash not in video_metadata:
        raise HTTPException(404, "Video not found")
    return video_metadata[video_hash]

@router.get("/search")
def search_video(query: str, video_hash: str, top_k: int = 5):
    try:
        if video_hash not in video_metadata:
            raise HTTPException(404, "Video not found")
        
        if video_metadata[video_hash]["status"] != "completed":
            raise HTTPException(400, "Video still processing")

        video_lang = video_metadata[video_hash].get("language", "en")
        video_lang_name = LANGUAGE_NAMES.get(video_lang, "english")

        # Query ko video ki language mein translate karo for better matching
        video_lang = video_metadata[video_hash].get("language", "en")

        if video_lang != "en":
            # Hindi/Spanish video mein English query — translate karo
            translated_query = translate_query(query, lang_names.get(video_lang, "english"))
            print(f"Query translation: '{query}' → '{translated_query}'")
        else:
            # English video mein English query — original hi rakho
            translated_query = query
            print(f"No translation needed: '{query}'")

        # Text + OCR search — translated query se
        text_results = search_engine.search(translated_query, video_hash, top_k)

        # Visual CLIP search — translated query se (CLIP multilingual embeddings handle karta hai)
        visual_results = clip_engine.search(translated_query, video_hash, top_k)

        # Add text field to visual results
        for r in visual_results:
            r["text"] = f"Visual match at {r['timestamp']:.1f}s"

        # Sirf high confidence visual results lo
        confident_visual = [r for r in visual_results if r["relevance_score"] >= 0.25]

        # Merge and deduplicate
        seen = set()
        merged = []

        all_results = confident_visual + text_results
        for r in sorted(all_results, key=lambda x: x["relevance_score"], reverse=True):
            ts = round(r["timestamp"])
            if ts not in seen:
                seen.add(ts)
                merged.append(r)

        return {
            "query": query,
            "translated_query": translated_query if translated_query != query else None,
            "results": merged[:top_k],
            "total": len(merged[:top_k])
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"Search failed: {str(e)}")

@router.post("/chat")
def chat(query: str, video_hash: str):
    try:
        if video_hash not in video_metadata:
            raise HTTPException(404, "Video not found")
        
        if video_metadata[video_hash]["status"] != "completed":
            raise HTTPException(400, "Video still processing")
        
        transcript = video_metadata[video_hash]["transcript"]
        
        if not transcript:
            return {"query": query, "answer": "No transcript available for this video."}
        
        answer = chat_with_video(query, transcript)
        
        return {"query": query, "answer": answer}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"Chat failed: {str(e)}")

@router.get("/video/{video_hash}")
def get_video(video_hash: str):
    if video_hash not in video_metadata:
        raise HTTPException(404, "Video not found")
    
    file_path = video_metadata[video_hash]["file_path"]
    
    if not os.path.exists(file_path):
        raise HTTPException(404, "Video file not found")
    
    return FileResponse(file_path)

@router.delete("/video/{video_hash}")
def delete_video(video_hash: str):
    try:
        if video_hash not in video_metadata:
            raise HTTPException(404, "Video not found")
        
        file_path = video_metadata[video_hash]["file_path"]
        if os.path.exists(file_path):
            os.remove(file_path)
        
        frames_dir = f"data/frames/{video_hash}"
        if os.path.exists(frames_dir):
            shutil.rmtree(frames_dir)
        
        index_file = f"data/indexed_data/{video_hash}.index"
        if os.path.exists(index_file):
            os.remove(index_file)

        lang_file = f"data/indexed_data/{video_hash}.lang"
        if os.path.exists(lang_file):
            os.remove(lang_file)
        
        del video_metadata[video_hash]
        
        return {"message": "Video deleted successfully"}
        
    except Exception as e:
        raise HTTPException(500, f"Deletion failed: {str(e)}")
    
@router.get("/frame/{video_hash}/{timestamp}")
def get_frame(video_hash: str, timestamp: float):
    frame_dir = f"data/frames/{video_hash}"
    if not os.path.exists(frame_dir):
        raise HTTPException(404, "Frames not found")
    
    frames = os.listdir(frame_dir)
    if not frames:
        raise HTTPException(404, "No frames found")
    
    closest = min(frames, key=lambda f: abs(float(f.split('_')[1].replace('.jpg','')) - timestamp))
    frame_path = os.path.join(frame_dir, closest)
    
    return FileResponse(frame_path, media_type="image/jpeg")

@router.get("/chapters/{video_hash}")
def get_chapters(video_hash: str):
    try:
        if video_hash not in video_metadata:
            raise HTTPException(404, "Video not found")
        
        if video_metadata[video_hash]["status"] != "completed":
            raise HTTPException(400, "Video still processing")
        
        transcript = video_metadata[video_hash]["transcript"]
        
        if not transcript:
            return {"chapters": []}
        
        chapters = generate_chapters(transcript)
        return {"chapters": chapters}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"Chapter generation failed: {str(e)}")
    
@router.get("/brief/{video_hash}")
def get_video_brief(video_hash: str):
    try:
        if video_hash not in video_metadata:
            raise HTTPException(404, "Video not found")
        
        if video_metadata[video_hash]["status"] != "completed":
            raise HTTPException(400, "Video still processing")
        
        transcript = video_metadata[video_hash]["transcript"]
        
        if not transcript:
            return {"brief": {}}
        
        brief = generate_video_brief(transcript)
        return {"brief": brief}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"Brief generation failed: {str(e)}")
    
@router.get("/export-clip/{video_hash}")
def export_video_clip(video_hash: str, timestamp: float, duration: int = 30):
    try:
        if video_hash not in video_metadata:
            raise HTTPException(404, "Video not found")
        
        if duration not in [10, 30, 60]:
            raise HTTPException(400, "Duration must be 10, 30, or 60 seconds")
        
        file_path = video_metadata[video_hash]["file_path"]
        
        if not os.path.exists(file_path):
            raise HTTPException(404, "Video file not found")
        
        output_dir = "data/clips"
        clip_path = export_clip(file_path, timestamp, duration, output_dir, video_hash)
        
        filename = f"vidiosense_clip_{int(timestamp)}s_{duration}s.mp4"
        
        return FileResponse(
            clip_path,
            media_type="video/mp4",
            filename=filename,
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"Export failed: {str(e)}")
    
@router.get("/notes/{video_hash}")
def get_smart_notes(video_hash: str):
    try:
        if video_hash not in video_metadata:
            raise HTTPException(404, "Video not found")
        if video_metadata[video_hash]["status"] != "completed":
            raise HTTPException(400, "Video still processing")
        transcript = video_metadata[video_hash]["transcript"]
        if not transcript:
            return {"notes": ""}
        notes = generate_smart_notes(transcript)
        return {"notes": notes}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"Notes generation failed: {str(e)}")

@router.get("/quiz/{video_hash}")
def get_quiz(video_hash: str):
    try:
        if video_hash not in video_metadata:
            raise HTTPException(404, "Video not found")
        if video_metadata[video_hash]["status"] != "completed":
            raise HTTPException(400, "Video still processing")
        transcript = video_metadata[video_hash]["transcript"]
        if not transcript:
            return {"quiz": []}
        quiz = generate_quiz(transcript)
        return {"quiz": quiz}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"Quiz generation failed: {str(e)}")

@router.get("/topic-segments/{video_hash}")
def get_topic_segments(video_hash: str, topic: str):
    try:
        if video_hash not in video_metadata:
            raise HTTPException(404, "Video not found")
        if video_metadata[video_hash]["status"] != "completed":
            raise HTTPException(400, "Video still processing")
        transcript = video_metadata[video_hash]["transcript"]
        video_language = video_metadata[video_hash].get("language", "en")
        segments = find_topic_segments(topic, transcript, video_language)
        if not segments:
            raise HTTPException(404, f"Topic '{topic}' not found in video")
        return {
            "topic": topic,
            "segments": segments,
            "total_segments": len(segments),
            "total_duration": sum(max(8, s['end'] - s['start']) for s in segments)
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"Topic search failed: {str(e)}")

@router.get("/topic-clip/{video_hash}")
def get_topic_clip(video_hash: str, topic: str):
    try:
        if video_hash not in video_metadata:
            raise HTTPException(404, "Video not found")
        
        transcript = video_metadata[video_hash]["transcript"]
        video_language = video_metadata[video_hash].get("language", "en")
        file_path = video_metadata[video_hash]["file_path"]
        
        if not os.path.exists(file_path):
            raise HTTPException(404, "Video file not found")
        
        # Translation — same as search endpoint
        if video_language != "en":
            translated_topic = translate_query(topic, LANGUAGE_NAMES.get(video_language, "english"))
            print(f"Topic translation: '{topic}' → '{translated_topic}'")
        else:
            translated_topic = topic
            print(f"No translation needed: '{topic}'")
        
        # Translated topic pass karo
        segments = find_topic_segments(translated_topic, transcript, video_language)
        
        if not segments:
            raise HTTPException(404, f"Topic '{topic}' not found")
        
        output_dir = "data/clips"
        clip_path = merge_topic_clips(file_path, segments, output_dir, topic, video_hash)
        
        filename = f"topic_{topic[:20]}_merged.mp4"
        
        return FileResponse(clip_path, media_type="video/mp4", filename=filename,
            headers={"Content-Disposition": f"attachment; filename={filename}"})
    
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(500, f"Topic clip failed: {str(e)}")