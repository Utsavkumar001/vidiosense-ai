import pytesseract
import cv2
from typing import List, Dict
import os
import re

pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

def is_meaningful_text(text: str) -> bool:
    """Filter out garbage OCR text"""
    if not text or len(text.strip()) < 8:
        return False
    
    words = text.strip().split()
    if len(words) < 2:
        return False
    
    # Agar 50% se zyada characters special/garbage hain to skip karo
    clean_chars = sum(1 for c in text if c.isalnum() or c.isspace())
    total_chars = len(text)
    if total_chars > 0 and clean_chars / total_chars < 0.5:
        return False
    
    # Agar zyada random single characters hain to skip karo
    single_chars = sum(1 for w in words if len(w) == 1)
    if len(words) > 2 and single_chars / len(words) > 0.5:
        return False
    
    return True

def clean_text(text: str) -> str:
    """Clean OCR text"""
    # Multiple spaces/newlines remove karo
    text = re.sub(r'\n+', ' ', text)
    text = re.sub(r'\s+', ' ', text)
    # Special garbage characters remove karo
    text = re.sub(r'[^\w\s.,!?:;\'"-]', '', text)
    return text.strip()

def extract_text_from_frame(image_path: str) -> str:
    try:
        image = cv2.imread(image_path)
        if image is None:
            return ""
        
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # Better preprocessing
        denoised = cv2.fastNlMeansDenoising(gray, h=10)
        _, thresh = cv2.threshold(denoised, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        
        # Tesseract config — only readable text
        config = '--psm 6 --oem 3'
        text = pytesseract.image_to_string(thresh, config=config)
        
        return text.strip()
    
    except Exception as e:
        print(f"OCR error for {image_path}: {str(e)}")
        return ""

def extract_text_from_frames(frames_data: List[Dict]) -> List[Dict]:
    ocr_results = []
    
    for frame in frames_data:
        text = extract_text_from_frame(frame["path"])
        cleaned = clean_text(text)
        
        # Sirf meaningful text rakho
        if is_meaningful_text(cleaned):
            ocr_results.append({
                "timestamp": frame["timestamp"],
                "text": cleaned,
                "frame_id": frame["frame_id"]
            })
    
    print(f"OCR completed. Text found in {len(ocr_results)} frames.")
    return ocr_results