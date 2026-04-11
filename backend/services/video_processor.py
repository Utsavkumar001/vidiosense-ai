import cv2
import os
from typing import List, Dict

class VideoProcessor:
    def __init__(self):
        self.frame_output = "backend/data/frames"
        
    def extract_frames_with_metadata(
        self, 
        video_path: str, 
        video_hash: str,
        interval: int = 1
    ) -> List[Dict]:
        """Extract frames with timestamp metadata"""
        
        output_dir = f"{self.frame_output}/{video_hash}"
        os.makedirs(output_dir, exist_ok=True)
        
        cap = cv2.VideoCapture(video_path)
        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        frame_interval = int(fps * interval)
        
        frames_data = []
        count = 0
        saved = 0
        
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break
            
            if count % frame_interval == 0:
                timestamp = count / fps
                frame_path = f"{output_dir}/frame_{saved}_{int(timestamp)}.jpg"
                
                cv2.imwrite(frame_path, frame)
                
                frames_data.append({
                    "frame_id": saved,
                    "timestamp": timestamp,
                    "path": frame_path
                })
                
                saved += 1
            
            count += 1
        
        cap.release()
        
        print(f"Extracted {saved} frames from video")
        
        return frames_data
    
    def get_video_duration(self, video_path: str) -> float:
        """Get video duration in seconds"""
        cap = cv2.VideoCapture(video_path)
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        duration = frame_count / fps
        cap.release()
        return duration
    
    def extract_frame_at_timestamp(
        self, 
        video_path: str, 
        timestamp: float
    ) -> str:
        """Extract single frame at specific timestamp"""
        cap = cv2.VideoCapture(video_path)
        fps = cap.get(cv2.CAP_PROP_FPS)
        
        frame_number = int(timestamp * fps)
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_number)
        
        ret, frame = cap.read()
        
        if ret:
            output_path = f"backend/data/temp_audio/frame_{int(timestamp)}.jpg"
            cv2.imwrite(output_path, frame)
            cap.release()
            return output_path
        
        cap.release()
        return None