import { useState, useRef } from 'react'
import axios from 'axios'
import ReactMarkdown from 'react-markdown'
import remarkMath from 'remark-math'
import rehypeKatex from 'rehype-katex'
import 'katex/dist/katex.min.css'

const API_BASE = 'http://localhost:8000/api'

export default function App() {
  const [videoFile, setVideoFile] = useState(null)
  const [videoHash, setVideoHash] = useState(null)
  const [uploading, setUploading] = useState(false)
  const [uploadProgress, setUploadProgress] = useState(0)
  const [processing, setProcessing] = useState(false)
  const [processingStep, setProcessingStep] = useState('')
  const [estimatedTime, setEstimatedTime] = useState(0)
  const [isReady, setIsReady] = useState(false)
  const [query, setQuery] = useState('')
  const [results, setResults] = useState([])
  const [searching, setSearching] = useState(false)
  const [chatQuery, setChatQuery] = useState('')
  const [chatResponse, setChatResponse] = useState('')
  const [chatLoading, setChatLoading] = useState(false)
  const [chapters, setChapters] = useState([])
  const [chaptersLoading, setChaptersLoading] = useState(false)
  const [brief, setBrief] = useState(null)
  const [briefLoading, setBriefLoading] = useState(false)
  const [exportingClip, setExportingClip] = useState(null)
  const [detectedLanguage, setDetectedLanguage] = useState(null)
  const [studentMode, setStudentMode] = useState(false)
  const [notes, setNotes] = useState('')
  const [notesLoading, setNotesLoading] = useState(false)
  const [quiz, setQuiz] = useState([])
  const [quizLoading, setQuizLoading] = useState(false)
  const [quizAnswers, setQuizAnswers] = useState({})
  const [quizSubmitted, setQuizSubmitted] = useState(false)
  const [topicQuery, setTopicQuery] = useState('')
  const [topicLoading, setTopicLoading] = useState(false)
  const [topicSegments, setTopicSegments] = useState(null)
  const [topicExporting, setTopicExporting] = useState(false)

  const videoRef = useRef(null)
  const fileInputRef = useRef(null)

  const handleFileSelect = (e) => {
    const file = e.target.files[0]
    if (!file) return
    if (file.size > 500 * 1024 * 1024) {
      alert('File too large! Please upload under 500MB.')
      return
    }
    setVideoFile(file)
    setVideoHash(null)
    setIsReady(false)
    setResults([])
    setChatResponse('')
    setChapters([])
    setUploadProgress(0)
    const est = Math.max(1, Math.ceil(file.size / (1024 * 1024 * 5)))
    setEstimatedTime(est)
  }

  const checkProcessingStatus = (hash) => {
    let finished = false
    const steps = ['Extracting frames...', 'Transcribing audio...', 'Running OCR...', 'CLIP indexing...', 'Almost done...']
    let stepIndex = 0

    const stepInterval = setInterval(() => {
      setProcessingStep(steps[stepIndex % steps.length])
      stepIndex++
    }, 4000)

    const interval = setInterval(async () => {
      if (finished) return
      try {
        const res = await axios.get(`${API_BASE}/video-status/${hash}`)
        if (res.data.status === 'completed') {
          setDetectedLanguage(res.data.language)
          finished = true
          clearInterval(interval)
          clearInterval(stepInterval)
          setProcessing(false)
          setProcessingStep('')
          setIsReady(true)
        } else if (res.data.status === 'failed') {
          finished = true
          clearInterval(interval)
          clearInterval(stepInterval)
          setProcessing(false)
          alert('Processing failed: ' + res.data.error)
        }
      } catch {
        finished = true
        clearInterval(interval)
        clearInterval(stepInterval)
      }
    }, 3000)
  }

  const handleUpload = async () => {
    if (!videoFile) return
    setUploading(true)
    setUploadProgress(0)
    const formData = new FormData()
    formData.append('file', videoFile)
    try {
      const res = await axios.post(`${API_BASE}/upload-video`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        onUploadProgress: (e) => setUploadProgress(Math.round((e.loaded * 100) / e.total))
      })
      setVideoHash(res.data.video_hash)
      if (res.data.status === 'processing') {
        setProcessing(true)
        setProcessingStep('Starting...')
        checkProcessingStatus(res.data.video_hash)
      } else if (res.data.status === 'ready') {
        setDetectedLanguage(res.data.language)
        setIsReady(true)
      }
    } catch (error) {
      alert('Upload failed: ' + (error.response?.data?.detail || error.message))
    } finally {
      setUploading(false)
    }
  }

  const handleSearch = async () => {
    if (!query.trim() || !videoHash || !isReady) return
    setSearching(true)
    setResults([])
    try {
      const res = await axios.get(`${API_BASE}/search`, {
        params: { query, video_hash: videoHash, top_k: 5 }
      })
      setResults(res.data.results)
    } catch (error) {
      alert('Search failed: ' + error.message)
    } finally {
      setSearching(false)
    }
  }

  const handleChat = async () => {
    if (!chatQuery.trim() || !isReady) return
    setChatLoading(true)
    setChatResponse('')
    try {
      const res = await axios.post(`${API_BASE}/chat`, null, {
        params: { query: chatQuery, video_hash: videoHash }
      })
      setChatResponse(res.data.answer)
    } catch (error) {
      alert('Chat failed: ' + error.message)
    } finally {
      setChatLoading(false)
    }
  }

  const loadChapters = async () => {
    if (!videoHash || !isReady) return
    setChaptersLoading(true)
    try {
      const res = await axios.get(`${API_BASE}/chapters/${videoHash}`)
      setChapters(res.data.chapters)
    } catch (error) {
      alert('Failed: ' + error.message)
    } finally {
      setChaptersLoading(false)
    }
  }

  const loadBrief = async () => {
    if (!videoHash || !isReady) return
    setBriefLoading(true)
    try {
      const res = await axios.get(`${API_BASE}/brief/${videoHash}`)
      setBrief(res.data.brief)
    } catch (error) {
      alert('Brief failed: ' + error.message)
    } finally {
      setBriefLoading(false)
    }
  }

  const exportClip = async (timestamp, duration = 30) => {
    setExportingClip(timestamp)
    try {
      const response = await axios.get(`${API_BASE}/export-clip/${videoHash}`, {
        params: { timestamp, duration },
        responseType: 'blob'
      })
      const url = window.URL.createObjectURL(new Blob([response.data]))
      const link = document.createElement('a')
      link.href = url
      link.setAttribute('download', `clip_${Math.floor(timestamp)}s.mp4`)
      document.body.appendChild(link)
      link.click()
      link.remove()
      window.URL.revokeObjectURL(url)
    } catch (error) {
      alert('Export failed: ' + error.message)
    } finally {
      setExportingClip(null)
    }
  }

  const jumpToTimestamp = (ts) => {
    if (videoRef.current) {
      videoRef.current.currentTime = ts
      videoRef.current.play()
    }
  }

  const loadNotes = async () => {
  setNotesLoading(true)
  try {
    const res = await axios.get(`${API_BASE}/notes/${videoHash}`)
    setNotes(res.data.notes)
  } catch (error) {
    alert('Notes failed: ' + error.message)
  } finally {
    setNotesLoading(false)
  }
}

const loadQuiz = async () => {
  setQuizLoading(true)
  setQuiz([])
  setQuizAnswers({})
  setQuizSubmitted(false)
  try {
    const res = await axios.get(`${API_BASE}/quiz/${videoHash}`)
    setQuiz(res.data.quiz)
  } catch (error) {
    alert('Quiz failed: ' + error.message)
  } finally {
    setQuizLoading(false)
  }
}

const findTopicSegments = async () => {
  if (!topicQuery.trim()) return
  setTopicLoading(true)
  setTopicSegments(null)
  try {
    const res = await axios.get(`${API_BASE}/topic-segments/${videoHash}`, {
      params: { topic: topicQuery }
    })
    setTopicSegments(res.data)
  } catch (error) {
    alert('Topic not found in video. Try a different keyword.')
  } finally {
    setTopicLoading(false)
  }
}

const exportTopicClip = async () => {
  setTopicExporting(true)
  try {
    const response = await axios.get(`${API_BASE}/topic-clip/${videoHash}`, {
      params: { topic: topicQuery },
      responseType: 'blob'
    })
    const url = window.URL.createObjectURL(new Blob([response.data]))
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', `topic_${topicQuery}.mp4`)
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)
  } catch (error) {
    alert('Export failed: ' + error.message)
  } finally {
    setTopicExporting(false)
  }
}

const getQuizScore = () => {
  return quiz.filter((q, i) => quizAnswers[i] === q.correct).length
}

  const fmt = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`

  const sourceBadgeColor = (source) => {
    if (source === 'visual') return 'bg-emerald-500/40 text-emerald-300'
    if (source === 'ocr') return 'bg-amber-500/40 text-amber-300'
    return 'bg-blue-500/40 text-blue-300'
  }

  const markdownComponents = {
    h2: ({node, ...props}) => <h2 style={{color: '#a5b4fc', fontSize: '1rem', fontWeight: '600', marginTop: '1rem', marginBottom: '0.5rem'}} {...props} />,
    h3: ({node, ...props}) => <h3 style={{color: '#818cf8', fontSize: '0.9rem', fontWeight: '600', marginTop: '0.75rem', marginBottom: '0.25rem'}} {...props} />,
    strong: ({node, ...props}) => <strong style={{color: '#e2e8f0', fontWeight: '600'}} {...props} />,
    ul: ({node, ...props}) => <ul style={{paddingLeft: '1.2rem', marginTop: '0.4rem', marginBottom: '0.4rem'}} {...props} />,
    ol: ({node, ...props}) => <ol style={{paddingLeft: '1.2rem', marginTop: '0.4rem', marginBottom: '0.4rem'}} {...props} />,
    li: ({node, ...props}) => <li style={{color: 'rgba(255,255,255,0.75)', marginBottom: '0.25rem', fontSize: '0.875rem'}} {...props} />,
    p: ({node, ...props}) => <p style={{color: 'rgba(255,255,255,0.8)', lineHeight: '1.7', fontSize: '0.875rem', marginBottom: '0.5rem'}} {...props} />,
    code: ({node, inline, ...props}) => inline
      ? <code style={{background: 'rgba(99,102,241,0.2)', color: '#a5b4fc', padding: '0.1rem 0.3rem', borderRadius: '4px', fontSize: '0.82rem'}} {...props} />
      : <code style={{display: 'block', background: 'rgba(0,0,0,0.4)', color: '#6ee7b7', padding: '0.75rem', borderRadius: '8px', fontSize: '0.82rem', marginTop: '0.5rem', overflowX: 'auto'}} {...props} />,
    blockquote: ({node, ...props}) => <blockquote style={{borderLeft: '3px solid #818cf8', paddingLeft: '0.75rem', marginLeft: '0', color: 'rgba(255,255,255,0.6)', fontStyle: 'italic'}} {...props} />,
  }

  return (
    <div className="min-h-screen text-white" style={{
      background: 'linear-gradient(135deg, #0f0c29 0%, #1a1a4e 40%, #24243e 100%)',
      fontFamily: "'Segoe UI', system-ui, sans-serif"
    }}>
      {/* Animated background blobs */}
      <div className="fixed inset-0 overflow-hidden pointer-events-none">
        <div className="absolute -top-40 -left-40 w-96 h-96 rounded-full opacity-20 blur-3xl" style={{background: 'radial-gradient(circle, #7c3aed, transparent)'}} />
        <div className="absolute top-1/2 -right-40 w-80 h-80 rounded-full opacity-15 blur-3xl" style={{background: 'radial-gradient(circle, #2563eb, transparent)'}} />
        <div className="absolute -bottom-40 left-1/3 w-72 h-72 rounded-full opacity-10 blur-3xl" style={{background: 'radial-gradient(circle, #db2777, transparent)'}} />
      </div>

      <div className="relative max-w-4xl mx-auto px-4 py-10">

        {/* Header */}
        <div className="text-center mb-12">
          <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full text-xs font-semibold mb-4 tracking-widest uppercase" style={{background: 'rgba(124,58,237,0.2)', border: '1px solid rgba(124,58,237,0.4)', color: '#a78bfa'}}>
            ✦ Semantic AI Engine
          </div>
          <h1 className="text-6xl font-black mb-3 tracking-tight" style={{
            background: 'linear-gradient(135deg, #e0c3fc 0%, #8ec5fc 50%, #c3cfe2 100%)',
            WebkitBackgroundClip: 'text',
            WebkitTextFillColor: 'transparent'
          }}>
            VidioSense
          </h1>
          <p className="text-lg" style={{color: 'rgba(255,255,255,0.5)'}}>Search inside any video using natural language</p>
        </div>

        {/* Upload Card */}
        <div className="rounded-2xl p-6 mb-5" style={{background: 'rgba(255,255,255,0.05)', border: '1px solid rgba(255,255,255,0.1)', backdropFilter: 'blur(20px)'}}>
          <h2 className="text-sm font-semibold uppercase tracking-widest mb-4" style={{color: 'rgba(255,255,255,0.5)'}}>Upload Video</h2>

          <input ref={fileInputRef} type="file" accept="video/*" onChange={handleFileSelect} className="hidden" />

          <div className="flex gap-3 flex-wrap items-center">
            <button
              onClick={() => fileInputRef.current?.click()}
              disabled={uploading || processing}
              className="px-4 py-2.5 rounded-xl text-sm font-medium transition-all"
              style={{background: 'rgba(255,255,255,0.1)', border: '1px solid rgba(255,255,255,0.15)'}}
            >
              {videoFile ? `📁 ${videoFile.name.slice(0, 25)}...` : '+ Choose Video'}
            </button>

            <button
              onClick={handleUpload}
              disabled={!videoFile || uploading || processing}
              className="px-5 py-2.5 rounded-xl text-sm font-semibold transition-all disabled:opacity-40"
              style={{background: 'linear-gradient(135deg, #7c3aed, #2563eb)'}}
            >
              {uploading ? `Uploading ${uploadProgress}%` : processing ? '⚙️ Processing...' : '🚀 Upload & Analyze'}
            </button>

            {isReady && (
              <span className="px-4 py-2 rounded-xl text-sm font-medium" style={{background: 'rgba(16,185,129,0.2)', color: '#6ee7b7', border: '1px solid rgba(16,185,129,0.3)'}}>
                ✓ Ready
              </span>
            )}
          </div>

          {/* Upload progress */}
          {uploading && (
            <div className="mt-4">
              <div className="w-full rounded-full h-1.5 mb-1" style={{background: 'rgba(255,255,255,0.1)'}}>
                <div className="h-1.5 rounded-full transition-all" style={{width: `${uploadProgress}%`, background: 'linear-gradient(90deg, #7c3aed, #2563eb)'}} />
              </div>
              <p className="text-xs" style={{color: 'rgba(255,255,255,0.4)'}}>Uploading... {uploadProgress}%</p>
            </div>
          )}

          {/* Processing status */}
          {processing && (
            <div className="mt-4">
              <div className="w-full rounded-full h-1.5 mb-2 overflow-hidden" style={{background: 'rgba(255,255,255,0.1)'}}>
                <div className="h-1.5 rounded-full animate-pulse w-full" style={{background: 'linear-gradient(90deg, #f59e0b, #ef4444)'}} />
              </div>
              <div className="flex justify-between items-center">
                <p className="text-xs" style={{color: '#fbbf24'}}>⚙️ {processingStep}</p>
                <p className="text-xs" style={{color: 'rgba(255,255,255,0.3)'}}>Est. ~{estimatedTime} min</p>
              </div>
            </div>
          )}
        </div>

        {/* Video Player */}
        {videoFile && (
          <div className="rounded-2xl p-5 mb-5" style={{background: 'rgba(255,255,255,0.05)', border: '1px solid rgba(255,255,255,0.1)', backdropFilter: 'blur(20px)'}}>
            <h2 className="text-sm font-semibold uppercase tracking-widest mb-3" style={{color: 'rgba(255,255,255,0.5)'}}>Preview</h2>
            <video ref={videoRef} src={URL.createObjectURL(videoFile)} controls className="w-full rounded-xl" style={{maxHeight: '320px'}} />
            {detectedLanguage && (
              <div className="mt-3 flex items-center gap-2">
                <span className="px-3 py-1 rounded-full text-xs font-semibold"
                  style={{background: 'rgba(99,102,241,0.2)', color: '#a5b4fc', border: '1px solid rgba(99,102,241,0.3)'}}>
                  🌐 Detected: {detectedLanguage.toUpperCase()}
                </span>
                <span className="text-xs" style={{color: 'rgba(255,255,255,0.3)'}}>
                  Search in any language
                </span>
              </div>
            )}
          </div>
        )}

        {/* Video Brief */}
        {(isReady || briefLoading) && (
          <div className="rounded-2xl p-6 mb-5" style={{background: 'rgba(255,255,255,0.05)', border: '1px solid rgba(255,255,255,0.1)', backdropFilter: 'blur(20px)'}}>
            <div className="flex justify-between items-center mb-4">
              <div>
                <h2 className="text-sm font-semibold uppercase tracking-widest" style={{color: 'rgba(255,255,255,0.5)'}}>Video Brief</h2>
                <p className="text-xs mt-0.5" style={{color: 'rgba(255,255,255,0.25)'}}>AI generated intelligence report</p>
              </div>
              {!brief && (
                <button
                  onClick={loadBrief}
                  disabled={briefLoading}
                  className="px-4 py-2 rounded-xl text-xs font-semibold disabled:opacity-40 transition-all"
                  style={{background: 'linear-gradient(135deg, #0ea5e9, #6366f1)'}}>
                  {briefLoading ? '⚡ Generating...' : '⚡ Generate Brief'}
                </button>
              )}
            </div>

            {briefLoading && (
              <div className="flex items-center gap-3 py-4">
                <div className="w-5 h-5 rounded-full border-2 border-t-transparent animate-spin" style={{borderColor: '#6366f1', borderTopColor: 'transparent'}} />
                <p className="text-sm" style={{color: 'rgba(255,255,255,0.4)'}}>Analyzing video content...</p>
              </div>
            )}

            {brief && Object.keys(brief).length > 0 && (
              <div className="space-y-4">
                <div className="flex gap-2 flex-wrap items-start">
                  <span className="px-3 py-1 rounded-full text-xs font-semibold" style={{background: 'rgba(99,102,241,0.3)', color: '#a5b4fc'}}>
                    {brief.type}
                  </span>
                  <span className="px-3 py-1 rounded-full text-xs font-semibold" style={{background: 'rgba(16,185,129,0.2)', color: '#6ee7b7'}}>
                    {brief.sentiment}
                  </span>
                  <span className="px-3 py-1 rounded-full text-xs font-semibold" style={{background: 'rgba(245,158,11,0.2)', color: '#fcd34d'}}>
                    {brief.difficulty}
                  </span>
                </div>

                <div>
                  <p className="text-xs uppercase tracking-widest mb-1" style={{color: 'rgba(255,255,255,0.3)'}}>About</p>
                  <p className="text-sm font-medium" style={{color: 'rgba(255,255,255,0.85)'}}>{brief.topic}</p>
                </div>

                <div className="p-4 rounded-xl" style={{background: 'rgba(99,102,241,0.1)', border: '1px solid rgba(99,102,241,0.2)'}}>
                  <p className="text-xs uppercase tracking-widest mb-1" style={{color: '#818cf8'}}>💡 Key Insight</p>
                  <p className="text-sm" style={{color: 'rgba(255,255,255,0.8)'}}>{brief.main_insight}</p>
                </div>

                <div>
                  <p className="text-xs uppercase tracking-widest mb-2" style={{color: 'rgba(255,255,255,0.3)'}}>📍 Key Moments</p>
                  <div className="space-y-2">
                    {brief.key_moments?.map((km, i) => (
                      <div key={i} onClick={() => jumpToTimestamp(km.timestamp)}
                        className="flex gap-3 items-start p-3 rounded-xl cursor-pointer transition-all"
                        style={{background: 'rgba(255,255,255,0.05)'}}>
                        <span className="text-xs font-mono font-bold shrink-0 mt-0.5" style={{color: '#818cf8'}}>
                          {fmt(km.timestamp)}
                        </span>
                        <p className="text-sm" style={{color: 'rgba(255,255,255,0.7)'}}>{km.moment}</p>
                      </div>
                    ))}
                  </div>
                </div>

                <div className="flex gap-2 flex-wrap">
                  {brief.tags?.map((tag, i) => (
                    <span key={i} className="px-3 py-1 rounded-full text-xs cursor-pointer transition-all"
                      onClick={() => { setQuery(tag); handleSearch() }}
                      style={{background: 'rgba(255,255,255,0.08)', color: 'rgba(255,255,255,0.5)', border: '1px solid rgba(255,255,255,0.1)'}}>
                      #{tag}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {/* Search */}
        <div className="rounded-2xl p-6 mb-5" style={{background: 'rgba(255,255,255,0.05)', border: '1px solid rgba(255,255,255,0.1)', backdropFilter: 'blur(20px)'}}>
          <h2 className="text-sm font-semibold uppercase tracking-widest mb-4" style={{color: 'rgba(255,255,255,0.5)'}}>Search Inside Video</h2>

          <div className="flex gap-3">
            <input
              type="text"
              placeholder={isReady ? 'e.g. "What did speaker say about productivity?"' : 'Upload a video first...'}
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
              disabled={!isReady}
              className="flex-1 px-4 py-3 rounded-xl text-sm outline-none transition-all disabled:opacity-40"
              style={{background: 'rgba(255,255,255,0.08)', border: '1px solid rgba(255,255,255,0.12)', color: 'white'}}
            />
            <button
              onClick={handleSearch}
              disabled={searching || !isReady}
              className="px-6 py-3 rounded-xl text-sm font-semibold disabled:opacity-40 transition-all"
              style={{background: 'linear-gradient(135deg, #059669, #2563eb)'}}
            >
              {searching ? '...' : 'Search'}
            </button>
          </div>

          {results.length > 0 && (
            <div className="mt-5 space-y-2">
              <p className="text-xs mb-3" style={{color: 'rgba(255,255,255,0.4)'}}>{results.length} results found</p>
              {results.map((r, i) => (
                <div key={i} onClick={() => jumpToTimestamp(r.timestamp)}
                  className="p-4 rounded-xl cursor-pointer transition-all group"
                  style={{background: 'rgba(255,255,255,0.05)', border: '1px solid rgba(255,255,255,0.08)'}}>
                  <div className="flex justify-between items-center mb-1.5">
                    <span className="text-sm font-mono font-bold" style={{color: '#818cf8'}}>▶ {fmt(r.timestamp)}</span>
                    <div className="flex gap-2">
                      <span className={`text-xs px-2 py-0.5 rounded-full ${sourceBadgeColor(r.source)}`}>{r.source}</span>
                      <span className="text-xs px-2 py-0.5 rounded-full" style={{background: 'rgba(255,255,255,0.1)', color: 'rgba(255,255,255,0.5)'}}>
                        {(r.relevance_score * 100).toFixed(0)}%
                      </span>
                    </div>
                  </div>
                  <p className="text-sm" style={{color: 'rgba(255,255,255,0.7)'}}>{r.text}</p>

                  {/* Export buttons */}
                  <div className="mt-3 flex gap-2" onClick={(e) => e.stopPropagation()}>
                    <p className="text-xs mr-1 self-center" style={{color: 'rgba(255,255,255,0.3)'}}>Export clip:</p>
                    {[10, 30, 60].map(dur => (
                      <button
                        key={dur}
                        onClick={() => exportClip(r.timestamp, dur)}
                        disabled={exportingClip === r.timestamp}
                        className="px-3 py-1 rounded-lg text-xs font-medium transition-all disabled:opacity-40"
                        style={{background: 'rgba(255,255,255,0.08)', border: '1px solid rgba(255,255,255,0.12)', color: 'rgba(255,255,255,0.6)'}}>
                        {exportingClip === r.timestamp ? '⏳' : `${dur}s`}
                      </button>
                    ))}
                  </div>

                  {r.source === 'visual' && (
                    <div className="mt-2 overflow-hidden rounded-lg max-h-0 group-hover:max-h-96 transition-all duration-500">
                      <img
                        src={`${API_BASE}/frame/${videoHash}/${r.timestamp}`}
                        alt="frame"
                        className="w-full object-contain rounded-lg"
                        style={{background: '#000'}}
                        onError={(e) => e.target.style.display = 'none'}
                      />
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Chat */}
        <div className="rounded-2xl p-6 mb-5" style={{background: 'rgba(255,255,255,0.05)', border: '1px solid rgba(255,255,255,0.1)', backdropFilter: 'blur(20px)'}}>
          <h2 className="text-sm font-semibold uppercase tracking-widest mb-4" style={{color: 'rgba(255,255,255,0.5)'}}>Chat with Video</h2>
          <div className="flex gap-3">
            <input
              type="text"
              placeholder={isReady ? 'Ask anything about the video...' : 'Upload a video first...'}
              value={chatQuery}
              onChange={(e) => setChatQuery(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleChat()}
              disabled={!isReady}
              className="flex-1 px-4 py-3 rounded-xl text-sm outline-none disabled:opacity-40"
              style={{background: 'rgba(255,255,255,0.08)', border: '1px solid rgba(255,255,255,0.12)', color: 'white'}}
            />
            <button onClick={handleChat} disabled={chatLoading || !isReady}
              className="px-6 py-3 rounded-xl text-sm font-semibold disabled:opacity-40 transition-all"
              style={{background: 'linear-gradient(135deg, #7c3aed, #db2777)'}}>
              {chatLoading ? '...' : 'Ask'}
            </button>
          </div>

          {chatResponse && (
            <div className="mt-4 p-4 rounded-xl" style={{background: 'rgba(0,0,0,0.3)', border: '1px solid rgba(255,255,255,0.08)'}}>
              <ReactMarkdown
                remarkPlugins={[remarkMath]}
                rehypePlugins={[rehypeKatex]}
                components={markdownComponents}
              >
                {chatResponse}
              </ReactMarkdown>
            </div>
          )}
        </div>

        {/* Chapters */}
        <div className="rounded-2xl p-6 mb-5" style={{background: 'rgba(255,255,255,0.05)', border: '1px solid rgba(255,255,255,0.1)', backdropFilter: 'blur(20px)'}}>
          <div className="flex justify-between items-center mb-4">
            <h2 className="text-sm font-semibold uppercase tracking-widest" style={{color: 'rgba(255,255,255,0.5)'}}>Auto Chapters</h2>
            <button onClick={loadChapters} disabled={chaptersLoading || !isReady}
              className="px-4 py-2 rounded-xl text-xs font-semibold disabled:opacity-40 transition-all"
              style={{background: 'linear-gradient(135deg, #d97706, #dc2626)'}}>
              {chaptersLoading ? 'Generating...' : '✦ Generate'}
            </button>
          </div>
          {chapters.length > 0 ? (
            <div className="space-y-2">
              {chapters.map((ch, i) => (
                <div key={i} onClick={() => jumpToTimestamp(ch.start)}
                  className="p-4 rounded-xl cursor-pointer transition-all"
                  style={{background: 'rgba(255,255,255,0.05)', border: '1px solid rgba(255,255,255,0.08)'}}>
                  <div className="flex justify-between items-center mb-1">
                    <span className="text-sm font-semibold" style={{color: '#fbbf24'}}>{i + 1}. {ch.title}</span>
                    <span className="text-xs font-mono" style={{color: 'rgba(255,255,255,0.3)'}}>{fmt(ch.start)} – {fmt(ch.end)}</span>
                  </div>
                  <p className="text-xs" style={{color: 'rgba(255,255,255,0.5)'}}>{ch.summary}</p>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-xs" style={{color: 'rgba(255,255,255,0.3)'}}>Click Generate to auto-divide video into chapters.</p>
          )}
        </div>

        {/* Student Mode */}
{isReady && (
  <div className="rounded-2xl mb-5 overflow-hidden" style={{border: '1px solid rgba(99,102,241,0.3)'}}>
    {/* Header */}
    <div
      onClick={() => setStudentMode(!studentMode)}
      className="p-5 cursor-pointer flex justify-between items-center"
      style={{background: 'rgba(99,102,241,0.15)'}}>
      <div>
        <h2 className="text-sm font-semibold uppercase tracking-widest" style={{color: '#a5b4fc'}}>🎓 Student Mode</h2>
        <p className="text-xs mt-0.5" style={{color: 'rgba(255,255,255,0.3)'}}>Smart Notes · Quiz · Topic Clip Extractor</p>
      </div>
      <span style={{color: '#a5b4fc'}}>{studentMode ? '▲' : '▼'}</span>
    </div>

    {studentMode && (
      <div className="p-5 space-y-6" style={{background: 'rgba(99,102,241,0.05)'}}>

        {/* Smart Notes */}
        <div>
          <div className="flex justify-between items-center mb-3">
            <h3 className="text-sm font-semibold" style={{color: '#c4b5fd'}}>📝 Smart Notes</h3>
            <button onClick={loadNotes} disabled={notesLoading}
              className="px-4 py-1.5 rounded-xl text-xs font-semibold disabled:opacity-40"
              style={{background: 'linear-gradient(135deg, #6366f1, #8b5cf6)'}}>
              {notesLoading ? '⏳ Generating...' : 'Generate Notes'}
            </button>
          </div>
          {notesLoading && (
            <div className="flex items-center gap-2 py-3">
              <div className="w-4 h-4 rounded-full border-2 animate-spin" style={{borderColor: '#6366f1', borderTopColor: 'transparent'}} />
              <span className="text-xs" style={{color: 'rgba(255,255,255,0.4)'}}>Creating structured notes...</span>
            </div>
          )}
          {notes && (
            <div className="p-4 rounded-xl" style={{background: 'rgba(0,0,0,0.3)', border: '1px solid rgba(99,102,241,0.2)'}}>
              <ReactMarkdown
                remarkPlugins={[remarkMath]}
                rehypePlugins={[rehypeKatex]}
                components={markdownComponents}
              >
                {notes}
              </ReactMarkdown>
            </div>
          )}
        </div>

        {/* Divider */}
        <div style={{borderTop: '1px solid rgba(255,255,255,0.08)'}} />

        {/* Topic Clip Extractor */}
<div>
  <h3 className="text-sm font-semibold mb-1" style={{color: '#c4b5fd'}}>🎬 Topic Clip Extractor</h3>
  <p className="text-xs mb-3" style={{color: 'rgba(255,255,255,0.4)'}}>
    Enter a topic — find all moments discussing it, then export as one merged clip
  </p>
  <div className="flex gap-2">
    <input
      type="text"
      placeholder='e.g. "integration", "Newton laws", "photosynthesis"'
      value={topicQuery}
      onChange={(e) => { setTopicQuery(e.target.value); setTopicSegments(null) }}
      onKeyDown={(e) => e.key === 'Enter' && findTopicSegments()}
      className="flex-1 px-4 py-2.5 rounded-xl text-sm outline-none"
      style={{background: 'rgba(255,255,255,0.08)', border: '1px solid rgba(255,255,255,0.12)', color: 'white'}}
    />
    <button onClick={findTopicSegments} disabled={topicLoading || !topicQuery.trim()}
      className="px-4 py-2.5 rounded-xl text-xs font-semibold disabled:opacity-40"
      style={{background: 'linear-gradient(135deg, #6366f1, #8b5cf6)'}}>
      {topicLoading ? '⏳' : '🔍 Find'}
    </button>
  </div>

  {/* Segments Preview */}
  {topicSegments && (
    <div className="mt-3 p-4 rounded-xl" style={{background: 'rgba(0,0,0,0.2)', border: '1px solid rgba(99,102,241,0.3)'}}>
      <div className="flex justify-between items-center mb-3">
        <p className="text-xs font-semibold" style={{color: '#a5b4fc'}}>
          Found {topicSegments.total_segments} moment{topicSegments.total_segments > 1 ? 's' : ''} — ~{Math.round(topicSegments.total_duration)}s total
        </p>
        <button onClick={exportTopicClip} disabled={topicExporting}
          className="px-4 py-1.5 rounded-xl text-xs font-semibold disabled:opacity-40"
          style={{background: 'linear-gradient(135deg, #059669, #0891b2)'}}>
          {topicExporting ? '⏳ Exporting...' : '⬇ Export Merged Clip'}
        </button>
      </div>
      <div className="space-y-2">
        {topicSegments.segments.map((seg, i) => (
          <div key={i}
            onClick={() => jumpToTimestamp(seg.start)}
            className="flex gap-3 items-start p-2.5 rounded-lg cursor-pointer transition-all"
            style={{background: 'rgba(99,102,241,0.1)'}}>
            <span className="text-xs font-mono font-bold shrink-0" style={{color: '#818cf8'}}>
              ▶ {fmt(seg.start)}
            </span>
            <p className="text-xs" style={{color: 'rgba(255,255,255,0.6)'}}>{seg.text}</p>
          </div>
        ))}
      </div>
    </div>
  )}
</div>

        {/* Divider */}
        <div style={{borderTop: '1px solid rgba(255,255,255,0.08)'}} />

        {/* Quiz */}
        <div>
          <div className="flex justify-between items-center mb-3">
            <h3 className="text-sm font-semibold" style={{color: '#c4b5fd'}}>🎯 Quiz Yourself</h3>
            <button onClick={loadQuiz} disabled={quizLoading}
              className="px-4 py-1.5 rounded-xl text-xs font-semibold disabled:opacity-40"
              style={{background: 'linear-gradient(135deg, #d97706, #dc2626)'}}>
              {quizLoading ? '⏳ Generating...' : quiz.length > 0 ? '🔄 New Quiz' : 'Generate Quiz'}
            </button>
          </div>

          {quizLoading && (
            <div className="flex items-center gap-2 py-3">
              <div className="w-4 h-4 rounded-full border-2 animate-spin" style={{borderColor: '#d97706', borderTopColor: 'transparent'}} />
              <span className="text-xs" style={{color: 'rgba(255,255,255,0.4)'}}>Creating quiz questions...</span>
            </div>
          )}

          {quiz.length > 0 && (
            <div className="space-y-4">
              {quiz.map((q, qi) => (
                <div key={qi} className="p-4 rounded-xl" style={{background: 'rgba(0,0,0,0.2)', border: '1px solid rgba(255,255,255,0.08)'}}>
                  <div className="flex gap-2 mb-3">
                    <span className="text-xs px-2 py-0.5 rounded-full shrink-0" style={{background: 'rgba(217,119,6,0.2)', color: '#fcd34d'}}>Q{qi+1}</span>
                    <p className="text-sm font-medium" style={{color: 'rgba(255,255,255,0.9)'}}>{q.question}</p>
                  </div>
                  <div className="space-y-2">
                    {q.options.map((opt, oi) => {
                      let bg = 'rgba(255,255,255,0.05)'
                      let border = 'rgba(255,255,255,0.08)'
                      let color = 'rgba(255,255,255,0.7)'
                      if (quizAnswers[qi] === oi) {
                        bg = 'rgba(99,102,241,0.2)'
                        border = '#6366f1'
                        color = '#a5b4fc'
                      }
                      if (quizSubmitted) {
                        if (oi === q.correct) { bg = 'rgba(16,185,129,0.2)'; border = '#10b981'; color = '#6ee7b7' }
                        else if (quizAnswers[qi] === oi && oi !== q.correct) { bg = 'rgba(239,68,68,0.2)'; border = '#ef4444'; color = '#fca5a5' }
                      }
                      return (
                        <div key={oi}
                          onClick={() => !quizSubmitted && setQuizAnswers({...quizAnswers, [qi]: oi})}
                          className="px-3 py-2 rounded-lg text-sm cursor-pointer transition-all"
                          style={{background: bg, border: `1px solid ${border}`, color}}>
                          {opt}
                        </div>
                      )
                    })}
                  </div>
                  {quizSubmitted && (
                    <div className="mt-3 p-2 rounded-lg" style={{background: 'rgba(99,102,241,0.1)'}}>
                      <p className="text-xs" style={{color: '#a5b4fc'}}>💡 {q.explanation}</p>
                      <span className="text-xs cursor-pointer mt-1 inline-block" style={{color: '#818cf8'}}
                        onClick={() => jumpToTimestamp(q.timestamp)}>
                        ▶ Watch at {fmt(q.timestamp)}
                      </span>
                    </div>
                  )}
                </div>
              ))}

              {!quizSubmitted ? (
                <button
                  onClick={() => setQuizSubmitted(true)}
                  disabled={Object.keys(quizAnswers).length < quiz.length}
                  className="w-full py-3 rounded-xl text-sm font-semibold disabled:opacity-40"
                  style={{background: 'linear-gradient(135deg, #7c3aed, #2563eb)'}}>
                  Submit Quiz ({Object.keys(quizAnswers).length}/{quiz.length} answered)
                </button>
              ) : (
                <div className="p-4 rounded-xl text-center" style={{background: 'rgba(16,185,129,0.1)', border: '1px solid rgba(16,185,129,0.3)'}}>
                  <p className="text-2xl font-bold" style={{color: '#6ee7b7'}}>{getQuizScore()}/{quiz.length}</p>
                  <p className="text-sm mt-1" style={{color: 'rgba(255,255,255,0.5)'}}>
                    {getQuizScore() === quiz.length ? '🎉 Perfect score!' : getQuizScore() >= quiz.length/2 ? '👍 Good job!' : '📚 Review the video again'}
                  </p>
                </div>
              )}
            </div>
          )}
        </div>

      </div>
    )}
  </div>
)}

        {/* Use Cases */}
        <div className="rounded-2xl p-6" style={{background: 'rgba(255,255,255,0.03)', border: '1px solid rgba(255,255,255,0.07)'}}>
          <h2 className="text-sm font-semibold uppercase tracking-widest mb-4" style={{color: 'rgba(255,255,255,0.3)'}}>Built For</h2>
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
            {[
              {icon: '🎓', label: 'Lecture Search'},
              {icon: '🎙️', label: 'Podcast Insights'},
              {icon: '📋', label: 'Meeting Analysis'},
              {icon: '📹', label: 'CCTV Intelligence'},
              {icon: '🛡️', label: 'Content Moderation'},
              {icon: '🎬', label: 'Content Creation'},
            ].map((uc, i) => (
              <div key={i} className="px-4 py-3 rounded-xl text-sm" style={{background: 'rgba(255,255,255,0.05)', color: 'rgba(255,255,255,0.5)'}}>
                {uc.icon} {uc.label}
              </div>
            ))}
          </div>
        </div>

      </div>
    </div>
  )
}