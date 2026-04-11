from sentence_transformers import SentenceTransformer
import faiss
import numpy as np
from typing import List, Dict
import pickle
import os

# Load model once
model = SentenceTransformer("all-MiniLM-L6-v2")

class VideoSearchEngine:
    def __init__(self):
        self.indexes = {}  # video_hash -> FAISS index
        self.metadata = {}  # video_hash -> metadata
        
    def add_segments(self, transcript_data: List[Dict], video_hash: str):
        """Add transcript segments to search index"""
        
        if video_hash not in self.indexes:
            self.indexes[video_hash] = {
                "index": faiss.IndexFlatL2(384),
                "timestamps": [],
                "texts": [],
                "sources": []
            }
        
        texts = [item["text"] for item in transcript_data]
        
        if not texts:
            return
        
        # Generate embeddings
        embeddings = model.encode(texts)
        
        # Add to index
        self.indexes[video_hash]["index"].add(
            np.array(embeddings).astype("float32")
        )
        
        # Store metadata
        for item in transcript_data:
            self.indexes[video_hash]["timestamps"].append(item["start"])
            self.indexes[video_hash]["texts"].append(item["text"])
            self.indexes[video_hash]["sources"].append("transcript")
    
    def add_ocr_data(self, ocr_data: List[Dict], video_hash: str):
        """Add OCR text to search index"""
        
        if video_hash not in self.indexes:
            self.indexes[video_hash] = {
                "index": faiss.IndexFlatL2(384),
                "timestamps": [],
                "texts": [],
                "sources": []
            }
        
        texts = [item["text"] for item in ocr_data]
        
        if not texts:
            return
        
        # Generate embeddings
        embeddings = model.encode(texts)
        
        # Add to index
        self.indexes[video_hash]["index"].add(
            np.array(embeddings).astype("float32")
        )
        
        # Store metadata
        for item in ocr_data:
            self.indexes[video_hash]["timestamps"].append(item["timestamp"])
            self.indexes[video_hash]["texts"].append(item["text"])
            self.indexes[video_hash]["sources"].append("ocr")
    
    def search(
        self, 
        query: str, 
        video_hash: str, 
        top_k: int = 5
    ) -> List[Dict]:
        """
        Search for query in video
        
        Returns:
            List of top_k results with timestamps and text
        """
        
        if video_hash not in self.indexes:
            return []
        
        # Generate query embedding
        query_embedding = model.encode([query])
        
        # Search
        D, I = self.indexes[video_hash]["index"].search(
            np.array(query_embedding).astype("float32"),
            min(top_k, len(self.indexes[video_hash]["timestamps"]))
        )
        
        results = []
        
        for i, idx in enumerate(I[0]):
            if idx < len(self.indexes[video_hash]["timestamps"]):
                results.append({
                    "timestamp": self.indexes[video_hash]["timestamps"][idx],
                    "text": self.indexes[video_hash]["texts"][idx],
                    "source": self.indexes[video_hash]["sources"][idx],
                    "relevance_score": float(1 / (1 + D[0][i]))  # Convert distance to score
                })
        
        return results
    
    def save_index(self, video_hash: str):
        """Save index to disk"""
        
        if video_hash not in self.indexes:
            return
        
        output_dir = "backend/data/indexed_data"
        os.makedirs(output_dir, exist_ok=True)
        
        # Save FAISS index
        faiss.write_index(
            self.indexes[video_hash]["index"],
            f"{output_dir}/{video_hash}.index"
        )
        
        # Save metadata
        metadata = {
            "timestamps": self.indexes[video_hash]["timestamps"],
            "texts": self.indexes[video_hash]["texts"],
            "sources": self.indexes[video_hash]["sources"]
        }
        
        with open(f"{output_dir}/{video_hash}.metadata", "wb") as f:
            pickle.dump(metadata, f)
    
    def load_index(self, video_hash: str):
        """Load index from disk"""
        
        index_path = f"backend/data/indexed_data/{video_hash}.index"
        metadata_path = f"backend/data/indexed_data/{video_hash}.metadata"
        
        if not os.path.exists(index_path):
            return False
        
        # Load FAISS index
        index = faiss.read_index(index_path)
        
        # Load metadata
        with open(metadata_path, "rb") as f:
            metadata = pickle.load(f)
        
        self.indexes[video_hash] = {
            "index": index,
            "timestamps": metadata["timestamps"],
            "texts": metadata["texts"],
            "sources": metadata["sources"]
        }
        
        return True