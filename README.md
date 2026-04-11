# 🎬 VidioSense AI
### Semantic Video Intelligence Engine

> Search inside any video using natural language. Ask questions, get timestamped answers, export clips — in any language.

![VidioSense Demo](https://img.shields.io/badge/Status-Live-brightgreen) ![Python](https://img.shields.io/badge/Python-3.10+-blue) ![React](https://img.shields.io/badge/React-18-61DAFB) ![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-009688) ![License](https://img.shields.io/badge/License-MIT-yellow)

---

## ✨ What is VidioSense?

VidioSense is a multimodal AI-powered video search engine that lets you **search inside any video using natural language** — just like Google, but for video content.

Upload a lecture, podcast, meeting recording, or any video. VidioSense will:
- Transcribe the audio
- Read text on screen (OCR)
- Understand visual content (CLIP)
- Let you search, ask questions, and export exact moments

**No more scrubbing through hours of footage.**

---

## 🚀 Features

| Feature | Description |
|--------|-------------|
| 🔍 **Semantic Search** | Search by meaning, not just keywords — finds relevant moments even if exact words differ |
| 👁️ **Visual Search** | CLIP-powered visual understanding — search for what's *on screen*, not just what's *said* |
| 📝 **OCR Search** | Reads text visible in frames — slides, whiteboards, screens |
| 💬 **AI Chat** | Ask any question about the video, get answers with exact timestamps |
| 📑 **Auto Chapters** | AI automatically divides video into titled sections with summaries |
| ⚡ **Video Brief** | Instant intelligence report — topic, key moments, tags, sentiment |
| ✂️ **Clip Export** | Export any 10s / 30s / 60s clip directly from search results |
| 🌐 **Multi-language** | Detects video language automatically. Search in Hindi, get results from English video |
| 🖼️ **Frame Preview** | Hover over visual results to see the exact frame thumbnail |

---

## 🌐 Cross-Language Search (USP)

VidioSense automatically detects the video's language and translates your search query before matching:

```
Hindi video  →  Search "morning"  →  Results in Hindi ✅
English video →  Search "सुबह"    →  Results in English ✅
```

Powered by Groq's LLaMA 3.1 for real-time query translation.

---

## 🛠️ Tech Stack

**Backend**
- `FastAPI` — REST API
- `faster-whisper` — Audio transcription (multilingual)
- `CLIP (openai/clip-vit-base-patch32)` — Visual semantic search
- `sentence-transformers` — Text semantic search
- `Tesseract OCR` — Text extraction from frames
- `FFmpeg` — Frame extraction + clip export
- `Groq (LLaMA 3.1-8b)` — AI chat, chapters, brief, translation

**Frontend**
- `React 18` + `Vite`
- `Axios` — API communication
- `TailwindCSS` — Styling

---

## 📦 Installation

### Prerequisites
- Python 3.10+
- Node.js 18+
- FFmpeg installed and in PATH
- Tesseract OCR installed
- Groq API key (free at [console.groq.com](https://console.groq.com))

### 1. Clone the repo
```bash
git clone https://github.com/Utsavkumar001/vidiosense-ai.git
cd vidiosense-ai
```

### 2. Backend setup
```bash
cd backend
pip install -r requirements.txt
```

Create `.env` file in `backend/`:
```env
GROQ_API_KEY=your_groq_api_key_here
```

Start the backend:
```bash
python -m uvicorn main:app --reload
```

### 3. Frontend setup
```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:5173](http://localhost:5173) 🎉

---

## 🎯 Usage

1. **Upload** any video (MP4, AVI, MOV, MKV — up to 500MB)
2. Wait for processing (~1 min per 5MB)
3. **Search** using natural language — "person explaining productivity"
4. **Chat** — "What did the speaker say about morning routines?"
5. **Generate Brief** — instant AI summary of the entire video
6. **Generate Chapters** — auto-divided sections with timestamps
7. **Export Clip** — click any result → choose 10s / 30s / 60s → download

---

## 🏗️ Project Structure

```
vidiosense-ai/
├── backend/
│   ├── main.py                  # FastAPI app entry
│   ├── api/
│   │   └── routes.py            # All API endpoints
│   ├── services/
│   │   ├── speech_engine.py     # Whisper transcription
│   │   ├── clip_engine.py       # CLIP visual search
│   │   ├── search_engine.py     # Semantic text search
│   │   ├── ocr_engine.py        # Frame OCR
│   │   ├── video_processor.py   # Frame extraction
│   │   ├── chat_engine.py       # AI chat with Groq
│   │   ├── chapter_engine.py    # Auto chapter generation
│   │   ├── brief_engine.py      # Video brief generation
│   │   └── clip_exporter.py     # FFmpeg clip export
│   └── data/                    # Auto-created at runtime
│       ├── frames/              # Extracted video frames
│       ├── indexed_data/        # Search indices + transcripts
│       └── clips/               # Exported clips
├── frontend/
│   └── src/
│       └── App.jsx              # Main React app
└── README.md
```

---

## 🔌 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/upload-video` | Upload and process video |
| `GET` | `/api/video-status/{hash}` | Check processing status |
| `GET` | `/api/search` | Semantic + visual search |
| `POST` | `/api/chat` | AI chat with video |
| `GET` | `/api/brief/{hash}` | Generate video brief |
| `GET` | `/api/chapters/{hash}` | Generate auto chapters |
| `GET` | `/api/frame/{hash}/{timestamp}` | Get frame thumbnail |
| `GET` | `/api/export-clip/{hash}` | Export video clip |
| `DELETE` | `/api/video/{hash}` | Delete video + data |

---

## 💡 Use Cases

- 🎓 **Lecture Search** — Find any topic in recorded classes instantly
- 🎙️ **Podcast Insights** — Extract key moments without listening to everything
- 📋 **Meeting Analysis** — Search across hours of meeting recordings
- 📹 **CCTV Intelligence** — Find specific visual events in footage
- 🛡️ **Content Moderation** — Flag specific content at exact timestamps
- 🎬 **Content Creation** — Find and clip the best moments for reels

---

## ⚙️ Environment Variables

Create `backend/.env`:

```env
GROQ_API_KEY=gsk_xxxxxxxxxxxxxxxxxxxx
```

See `backend/.env.example` for reference.

---

## 🤝 Contributing

Pull requests welcome! For major changes, open an issue first.

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

---

<div align="center">
  <b>Built with ❤️ for developers, researchers, and creators</b><br/>
  <sub>VidioSense AI — Making every second of video searchable</sub>
</div>