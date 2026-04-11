from fastapi import APIRouter, UploadFile, File, BackgroundTasks, HTTPException
from fastapi.responses import FileResponse
from services.video_processor import VideoProcessor
from services.speech_engine import transcribe_video
from services.search_engine import VideoSearchEngine
from services.chat_engine import chat_with_video
from services.ocr_engine import extract_text_from_frames
import os
import hashlib
import json
import shutil

router = APIRouter()

# Initialize services
video_processor = VideoProcessor()
search_engine = VideoSearchEngine()

# Store video metadata
video_metadata = {}

def get_file_hash(file_path: str) -> str:
    """Generate hash for video file"""
    hash_md5 = hashlib.md5()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hash_md5.update(chunk)
    return hash_md5.hexdigest()

async def process_video_task(file_path: str, video_hash: str):
    """Background task for video processing"""
    try:
        # Step 1: Extract frames
        print(f"Extracting frames for {video_hash}...")
        frames_data = video_processor.extract_frames_with_metadata(file_path, video_hash)
        
        # Step 2: Transcribe audio
        print(f"Transcribing audio for {video_hash}...")
        transcript = transcribe_video(file_path)
        
        # Step 3: OCR on frames
        print(f"Extracting text from frames for {video_hash}...")
        ocr_data = extract_text_from_frames(frames_data)
        
        # Step 4: Index everything
        print(f"Indexing data for {video_hash}...")
        search_engine.add_segments(transcript, video_hash)
        search_engine.add_ocr_data(ocr_data, video_hash)
        
        # Step 5: Save index
        search_engine.save_index(video_hash)
        
        # Save metadata
        video_metadata[video_hash] = {
            "file_path": file_path,
            "transcript": transcript,
            "frames": len(frames_data),
            "status": "completed"
        }
        
        print(f"Processing completed for {video_hash}")
        
    except Exception as e:
        print(f"Error processing video: {str(e)}")
        video_metadata[video_hash] = {
            "status": "failed",
            "error": str(e)
        }

@router.post("/upload-video")
async def upload_video(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...)
):
    """Upload and process video"""
    try:
        # Validate file type
        if not file.filename.endswith(('.mp4', '.avi', '.mov', '.mkv')):
            raise HTTPException(400, "Invalid file type. Upload MP4, AVI, MOV, or MKV")
        
        # Save uploaded file
        file_path = f"sample_videos/{file.filename}"
        os.makedirs("sample_videos", exist_ok=True)
        
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        # Generate hash
        video_hash = get_file_hash(file_path)
        
        # Check if already processed
        if os.path.exists(f"backend/data/indexed_data/{video_hash}.index"):
            search_engine.load_index(video_hash)
            return {
                "message": "Video already processed",
                "video_hash": video_hash,
                "status": "ready"
            }
        
        # Initialize metadata
        video_metadata[video_hash] = {
            "file_path": file_path,
            "status": "processing"
        }
        
        # Start background processing
        background_tasks.add_task(process_video_task, file_path, video_hash)
        
        return {
            "message": "Video upload successful. Processing started.",
            "video_hash": video_hash,
            "status": "processing"
        }
        
    except Exception as e:
        raise HTTPException(500, f"Upload failed: {str(e)}")

@router.get("/video-status/{video_hash}")
def get_video_status(video_hash: str):
    """Check processing status"""
    if video_hash not in video_metadata:
        raise HTTPException(404, "Video not found")
    
    return video_metadata[video_hash]

@router.get("/search")
def search_video(query: str, video_hash: str, top_k: int = 5):
    """Search inside video"""
    try:
        if video_hash not in video_metadata:
            raise HTTPException(404, "Video not found")
        
        if video_metadata[video_hash]["status"] != "completed":
            raise HTTPException(400, "Video still processing")
        
        results = search_engine.search(query, video_hash, top_k)
        
        return {
            "query": query,
            "results": results,
            "total": len(results)
        }
        
    except Exception as e:
        raise HTTPException(500, f"Search failed: {str(e)}")

@router.post("/chat")
def chat(query: str, video_hash: str):
    """Chat with video using RAG"""
    try:
        if video_hash not in video_metadata:
            raise HTTPException(404, "Video not found")
        
        if video_metadata[video_hash]["status"] != "completed":
            raise HTTPException(400, "Video still processing")
        
        transcript = video_metadata[video_hash]["transcript"]
        
        answer = chat_with_video(query, transcript)
        
        return {
            "query": query,
            "answer": answer
        }
        
    except Exception as e:
        raise HTTPException(500, f"Chat failed: {str(e)}")

@router.get("/video/{video_hash}")
def get_video(video_hash: str):
    """Serve video file"""
    if video_hash not in video_metadata:
        raise HTTPException(404, "Video not found")
    
    file_path = video_metadata[video_hash]["file_path"]
    
    if not os.path.exists(file_path):
        raise HTTPException(404, "Video file not found")
    
    return FileResponse(file_path)

@router.delete("/video/{video_hash}")
def delete_video(video_hash: str):
    """Delete video and its data"""
    try:
        if video_hash not in video_metadata:
            raise HTTPException(404, "Video not found")
        
        # Delete video file
        file_path = video_metadata[video_hash]["file_path"]
        if os.path.exists(file_path):
            os.remove(file_path)
        
        # Delete frames
        frames_dir = f"backend/data/frames/{video_hash}"
        if os.path.exists(frames_dir):
            shutil.rmtree(frames_dir)
        
        # Delete index
        index_file = f"backend/data/indexed_data/{video_hash}.index"
        if os.path.exists(index_file):
            os.remove(index_file)
        
        # Remove metadata
        del video_metadata[video_hash]
        
        return {"message": "Video deleted successfully"}
        
    except Exception as e:
        raise HTTPException(500, f"Deletion failed: {str(e)}")