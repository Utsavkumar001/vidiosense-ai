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
from services.chapter_engine import generate_chapters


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

async def process_video_task(file_path: str, video_hash: str):
    try:
        print(f"Extracting frames for {video_hash}...")
        frames_data = video_processor.extract_frames_with_metadata(file_path, video_hash)
        
        print(f"Transcribing audio for {video_hash}...")
        transcript = transcribe_video(file_path)
        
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
        
        video_metadata[video_hash] = {
            "file_path": file_path,
            "transcript": transcript,
            "frames": len(frames_data),
            "status": "completed"
        }
        
        print(f"Processing completed for {video_hash}")
        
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
            
            video_metadata[video_hash] = {
                "file_path": file_path,
                "transcript": transcript,
                "frames": 0,
                "status": "completed"
            }
            
            print(f"Loaded existing index for {video_hash}, transcript segments: {len(transcript)}")
            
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
        
        # Text + OCR search
        text_results = search_engine.search(query, video_hash, top_k)

        # Visual CLIP search  
        visual_results = clip_engine.search(query, video_hash, top_k)

        # Add text field to visual results
        for r in visual_results:
            r["text"] = f"Visual match at {r['timestamp']:.1f}s"

        # Sirf high confidence visual results lo (40%+ match)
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
        
        del video_metadata[video_hash]
        
        return {"message": "Video deleted successfully"}
        
        
    except Exception as e:
        raise HTTPException(500, f"Deletion failed: {str(e)}")
    
@router.get("/frame/{video_hash}/{timestamp}")
def get_frame(video_hash: str, timestamp: float):
    frame_dir = f"data/frames/{video_hash}"
    if not os.path.exists(frame_dir):
        raise HTTPException(404, "Frames not found")
    
    # Find closest frame to timestamp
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