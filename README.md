# VidioSense AI
## Semantic Video Intelligence Engine

VidioSense AI is a multimodal video-search prototype that helps users find relevant moments inside videos using natural-language queries. It combines speech transcription, text embeddings, visual embeddings, OCR, and LLM-powered features.

## Why

Finding a specific moment in a long lecture, meeting, or video often requires manually scrubbing through the recording. VidioSense processes videos into searchable information so users can look for spoken content, concepts, or visual elements and jump to relevant timestamps.

## Features

- Speech transcription using faster-whisper
- Semantic transcript search
- Visual search using CLIP embeddings
- OCR for text visible in sampled frames
- Video Q&A with timestamp-aware context
- AI-generated chapter-style sections and summaries
- Short clip export around selected moments
- Cross-language query support using the configured LLM service

## System Overview

Video upload → audio transcription, frame extraction, CLIP indexing, OCR → searchable indexes → timestamped search results, Q&A, chapters, and clip export.

## Tech Stack

Backend: FastAPI, faster-whisper, OpenAI CLIP (clip-vit-base-patch32), sentence-transformers, Tesseract OCR, FFmpeg, Groq API for configured LLM features.
Frontend: React 18, Vite, Axios, Tailwind CSS.

## Setup

Requirements: Python 3.10+, Node.js 18+, FFmpeg and Tesseract installed and available on PATH. A Groq API key is required for features that use the LLM service.

Clone: git clone https://github.com/Utsavkumar001/vidiosense-ai.git

Backend:
1. cd backend
2. pip install -r requirements.txt
3. Create backend/.env and add GROQ_API_KEY=your_api_key_here
4. Run: python -m uvicorn main:app --reload

Frontend in a second terminal:
1. cd frontend
2. npm install
3. npm run dev
4. Open the local URL shown by Vite (commonly localhost:5173).

## Workflow

1. Upload a video.
2. Wait for processing and indexing.
3. Search with a natural-language query.
4. Review timestamped matches and frame previews.
5. Use Q&A, brief/chapter generation, or clip export where available.

## Repository Layout

- backend/main.py — API entry point
- backend/api/routes.py — routes
- backend/services — transcription, visual search, semantic search, OCR, processing, chat, chapters, brief, clip export
- frontend/src — frontend application

## API

The API includes video upload and processing status, search, chat, brief and chapter generation, frame retrieval, clip export, and video deletion. See backend/api/routes.py for the current endpoint definitions.

## Privacy & Configuration

Keep API keys in environment variables and never commit secrets. Processing may create frames, indexes, transcripts, and exported clips in backend data directories; review and remove generated data when no longer needed.

## Limitations

Processing time and resource use depend on duration, resolution, and hardware. Search quality depends on transcription, frame sampling, embeddings, and query phrasing. OCR can miss or misread text. LLM-generated answers and summaries can be incorrect and should be checked against the source video. Cross-language features depend on the configured service.

## Author

Utsav Kumar | https://github.com/Utsavkumar001