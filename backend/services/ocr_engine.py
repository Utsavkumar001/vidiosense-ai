import pytesseract
import cv2
from typing import List, Dict
import os
import pytesseract
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

def extract_text_from_frame(image_path: str) -> str:
    """Extract text from single frame using OCR"""
    try:
        image = cv2.imread(image_path)
        
        # Convert to grayscale
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # Apply thresholding for better OCR
        _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        
        # Extract text
        text = pytesseract.image_to_string(thresh)
        
        return text.strip()
    
    except Exception as e:
        print(f"OCR error for {image_path}: {str(e)}")
        return ""

def extract_text_from_frames(frames_data: List[Dict]) -> List[Dict]:
    """
    Extract text from all frames using OCR
    
    Args:
        frames_data: List of frame metadata
        
    Returns:
        List of OCR results with timestamps
    """
    
    ocr_results = []
    
    for frame in frames_data:
        text = extract_text_from_frame(frame["path"])
        
        # Only keep frames with actual text
        if text and len(text) > 5:
            ocr_results.append({
                "timestamp": frame["timestamp"],
                "text": text,
                "frame_id": frame["frame_id"]
            })
    
    print(f"OCR completed. Text found in {len(ocr_results)} frames.")
    
    return ocr_results