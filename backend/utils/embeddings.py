from sentence_transformers import SentenceTransformer
import numpy as np

# Load model once
text_model = SentenceTransformer("all-MiniLM-L6-v2")

def get_text_embedding(text: str) -> np.ndarray:
    """Generate embedding for text"""
    return text_model.encode(text)

def get_batch_embeddings(texts: list) -> np.ndarray:
    """Generate embeddings for multiple texts"""
    return text_model.encode(texts)

def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """Calculate cosine similarity between two embeddings"""
    return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))