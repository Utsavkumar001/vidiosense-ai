from transformers import CLIPProcessor, CLIPModel
from PIL import Image
import torch
import numpy as np
import os
import pickle
from typing import List, Dict

print("Loading CLIP model...")
clip_model = CLIPModel.from_pretrained("openai/clip-vit-base-patch32")
clip_processor = CLIPProcessor.from_pretrained("openai/clip-vit-base-patch32")
clip_model.eval()
print("CLIP model loaded!")

def get_image_embedding(image_path: str) -> np.ndarray:
    try:
        image = Image.open(image_path).convert("RGB")
        inputs = clip_processor(images=image, return_tensors="pt")
        with torch.no_grad():
            vision_outputs = clip_model.vision_model(**inputs)
            pooled = vision_outputs.pooler_output
            embedding = clip_model.visual_projection(pooled)
        emb = embedding.squeeze().numpy()
        norm = np.linalg.norm(emb)
        return emb / norm if norm > 0 else emb
    except Exception as e:
        print(f"CLIP image error {image_path}: {str(e)}")
        return None

def get_text_embedding(text: str) -> np.ndarray:
    try:
        inputs = clip_processor(text=[text], return_tensors="pt", padding=True, truncation=True)
        with torch.no_grad():
            text_outputs = clip_model.text_model(**inputs)
            pooled = text_outputs.pooler_output
            embedding = clip_model.text_projection(pooled)
        emb = embedding.squeeze().numpy()
        norm = np.linalg.norm(emb)
        return emb / norm if norm > 0 else emb
    except Exception as e:
        print(f"CLIP text error: {str(e)}")
        return None

def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-8))

class CLIPSearchEngine:
    def __init__(self):
        self.frame_embeddings = {}
    
    def index_frames(self, frames_data: List[Dict], video_hash: str):
        print(f"Indexing {len(frames_data)} frames with CLIP...")
        embeddings = []
    
        # Score normalize karne ke liye best frames lo
        seen_timestamps = set()
        for frame in frames_data:
            ts = round(frame["timestamp"])
            if ts in seen_timestamps:
                continue
            seen_timestamps.add(ts)
        
            emb = get_image_embedding(frame["path"])
            if emb is not None:
                # Normalize embedding for better cosine similarity
                norm = np.linalg.norm(emb)
                if norm > 0:
                    emb = emb / norm
                embeddings.append({
                    "embedding": emb,
                    "timestamp": frame["timestamp"],
                    "path": frame["path"]
                })
        self.frame_embeddings[video_hash] = embeddings
        print(f"CLIP indexed {len(embeddings)} frames")
    
    def search(self, query: str, video_hash: str, top_k: int = 5) -> List[Dict]:
        if video_hash not in self.frame_embeddings:
            return []
        if not self.frame_embeddings[video_hash]:
            return []
        
        query_emb = get_text_embedding(query)
        if query_emb is None:
            return []
        
        results = []
        for frame_data in self.frame_embeddings[video_hash]:
            score = cosine_similarity(query_emb, frame_data["embedding"])
            results.append({
                "timestamp": frame_data["timestamp"],
                "path": frame_data["path"],
                "relevance_score": score,
                "source": "visual"
            })
        
        results.sort(key=lambda x: x["relevance_score"], reverse=True)
        return results[:top_k]
    
    def save(self, video_hash: str):
        os.makedirs("data/indexed_data", exist_ok=True)
        path = f"data/indexed_data/{video_hash}.clip"
        with open(path, "wb") as f:
            pickle.dump(self.frame_embeddings[video_hash], f)
        print(f"CLIP embeddings saved for {video_hash}")
    
    def load(self, video_hash: str) -> bool:
        path = f"data/indexed_data/{video_hash}.clip"
        if not os.path.exists(path):
            return False
        with open(path, "rb") as f:
            self.frame_embeddings[video_hash] = pickle.load(f)
        print(f"CLIP embeddings loaded for {video_hash}")
        return True