import { useState, useRef } from 'react'
import axios from 'axios'

const API_BASE = 'http://localhost:8000/api'

function App() {
  const [videoFile, setVideoFile] = useState(null)
  const [videoHash, setVideoHash] = useState(null)
  const [uploading, setUploading] = useState(false)
  const [uploadProgress, setUploadProgress] = useState(0)
  const [processing, setProcessing] = useState(false)
  const [processingStep, setProcessingStep] = useState('')
  const [isReady, setIsReady] = useState(false)
  const [query, setQuery] = useState('')
  const [results, setResults] = useState([])
  const [searching, setSearching] = useState(false)
  const [chatQuery, setChatQuery] = useState('')
  const [chatResponse, setChatResponse] = useState('')
  const [chatLoading, setChatLoading] = useState(false)
  const [chapters, setChapters] = useState([])
  const [chaptersLoading, setChaptersLoading] = useState(false)

  const videoRef = useRef(null)
  const fileInputRef = useRef(null)

  const handleFileSelect = (e) => {
    const file = e.target.files[0]
    if (!file) return

    if (file.size > 100 * 1024 * 1024) {
      alert('File too large! Please upload a video under 100MB.')
      return
    }

    setVideoFile(file)
    setVideoHash(null)
    setIsReady(false)
    setResults([])
    setChatResponse('')
    setUploadProgress(0)
  }

  const handleUpload = async () => {
    if (!videoFile) {
      alert('Please select a video file first')
      return
    }

    setUploading(true)
    setUploadProgress(0)

    const formData = new FormData()
    formData.append('file', videoFile)

    try {
      const res = await axios.post(`${API_BASE}/upload-video`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        onUploadProgress: (progressEvent) => {
          const percent = Math.round((progressEvent.loaded * 100) / progressEvent.total)
          setUploadProgress(percent)
        }
      })

      setVideoHash(res.data.video_hash)

      if (res.data.status === 'processing') {
        setProcessing(true)
        setProcessingStep('Starting...')
        checkProcessingStatus(res.data.video_hash)
      } else if (res.data.status === 'ready') {
        setIsReady(true)
      }

    } catch (error) {
      alert('Upload failed: ' + (error.response?.data?.detail || error.message))
    } finally {
      setUploading(false)
    }
  }

  const checkProcessingStatus = async (hash) => {
    let alreadyNotified = false
    const steps = [
      'Extracting frames...',
      'Transcribing audio...',
      'Running OCR on frames...',
      'Indexing data...',
      'Almost done...'
    ]
    let stepIndex = 0

    const stepInterval = setInterval(() => {
      setProcessingStep(steps[stepIndex % steps.length])
      stepIndex++
    }, 4000)

    const interval = setInterval(async () => {
      try {
        const res = await axios.get(`${API_BASE}/video-status/${hash}`)

        if (res.data.status === 'completed' && !alreadyNotified) {
          alreadyNotified = true
          clearInterval(interval)
          clearInterval(stepInterval)
          setProcessing(false)
          setProcessingStep('')
          setIsReady(true)
        } else if (res.data.status === 'failed' && !alreadyNotified) {
          alreadyNotified = true
          clearInterval(interval)
          clearInterval(stepInterval)
          setProcessing(false)
          setProcessingStep('')
          alert('Processing failed: ' + res.data.error)
        }
      } catch (error) {
        clearInterval(interval)
        clearInterval(stepInterval)
      }
    }, 3000)
  }

  const handleSearch = async () => {
    if (!query.trim()) {
      alert('Please enter a search query')
      return
    }
    if (!videoHash || !isReady) {
      alert('Please upload and wait for video to finish processing')
      return
    }

    setSearching(true)
    setResults([])

    try {
      const res = await axios.get(`${API_BASE}/search`, {
        params: { query, video_hash: videoHash, top_k: 5 }
      })
      setResults(res.data.results)
    } catch (error) {
      alert('Search failed: ' + (error.response?.data?.detail || error.message))
    } finally {
      setSearching(false)
    }
  }

  const handleChat = async () => {
    if (!chatQuery.trim()) return
    if (!videoHash || !isReady) {
      alert('Please upload and process a video first')
      return
    }

    setChatLoading(true)
    setChatResponse('')

    try {
      const res = await axios.post(`${API_BASE}/chat`, null, {
        params: { query: chatQuery, video_hash: videoHash }
      })
      setChatResponse(res.data.answer)
    } catch (error) {
      alert('Chat failed: ' + (error.response?.data?.detail || error.message))
    } finally {
      setChatLoading(false)
    }
  }

  const jumpToTimestamp = (timestamp) => {
    if (videoRef.current) {
      videoRef.current.currentTime = timestamp
      videoRef.current.play()
    }
  }

  const formatTime = (seconds) => {
    const m = Math.floor(seconds / 60)
    const s = Math.floor(seconds % 60)
    return `${m}:${String(s).padStart(2, '0')}`
  }

  const loadChapters = async () => {
  if (!videoHash || !isReady) return
  setChaptersLoading(true)
  try {
    const res = await axios.get(`${API_BASE}/chapters/${videoHash}`)
    setChapters(res.data.chapters)
  } catch (error) {
    alert('Chapters load failed: ' + error.message)
  } finally {
    setChaptersLoading(false)
  }
}  

  return (
    <div className="min-h-screen bg-gradient-to-br from-indigo-900 via-purple-900 to-pink-900 text-white">
      <div className="max-w-5xl mx-auto p-6">

        {/* Header */}
        <div className="text-center mb-10 pt-6">
          <h1 className="text-5xl font-bold mb-3 bg-clip-text text-transparent bg-gradient-to-r from-blue-400 to-pink-400">
            VidioSense AI
          </h1>
          <p className="text-gray-300 text-lg">Semantic Video Intelligence Engine</p>
        </div>

        {/* Upload Section */}
        <div className="bg-white/10 backdrop-blur-lg rounded-2xl p-6 mb-6 border border-white/20">
          <h2 className="text-xl font-bold mb-4">📤 Upload Video</h2>

          <input
            ref={fileInputRef}
            type="file"
            accept="video/*"
            onChange={handleFileSelect}
            className="hidden"
          />

          <div className="flex gap-3 flex-wrap">
            <button
              onClick={() => fileInputRef.current?.click()}
              disabled={uploading || processing}
              className="px-5 py-2.5 bg-white/20 hover:bg-white/30 rounded-lg transition disabled:opacity-50"
            >
              {videoFile ? `📁 ${videoFile.name.slice(0, 30)}...` : 'Choose Video'}
            </button>

            <button
              onClick={handleUpload}
              disabled={!videoFile || uploading || processing}
              className="px-5 py-2.5 bg-gradient-to-r from-blue-500 to-purple-500 hover:from-blue-600 hover:to-purple-600 rounded-lg disabled:opacity-50 transition"
            >
              {uploading ? `Uploading ${uploadProgress}%` : processing ? 'Processing...' : 'Upload & Process'}
            </button>

            {isReady && (
              <span className="px-4 py-2.5 bg-green-500/30 text-green-300 rounded-lg">
                ✅ Ready to Search!
              </span>
            )}
          </div>

          {/* Upload Progress Bar */}
          {uploading && (
            <div className="mt-4">
              <div className="w-full bg-white/20 rounded-full h-2.5">
                <div
                  className="bg-blue-400 h-2.5 rounded-full transition-all duration-300"
                  style={{ width: `${uploadProgress}%` }}
                />
              </div>
              <p className="text-sm mt-1 text-gray-300">Uploading... {uploadProgress}%</p>
            </div>
          )}

          {/* Processing Status */}
          {processing && (
            <div className="mt-4">
              <div className="w-full bg-white/20 rounded-full h-2.5 overflow-hidden">
                <div className="bg-yellow-400 h-2.5 rounded-full animate-pulse w-full" />
              </div>
              <p className="text-sm mt-1 text-yellow-300">⚙️ {processingStep}</p>
            </div>
          )}
        </div>

        {/* Video Player */}
        {videoFile && (
          <div className="bg-white/10 backdrop-blur-lg rounded-2xl p-6 mb-6 border border-white/20">
            <h2 className="text-xl font-bold mb-4">🎥 Video Player</h2>
            <video
              ref={videoRef}
              src={URL.createObjectURL(videoFile)}
              controls
              className="w-full rounded-lg max-h-80"
            />
          </div>
        )}

        {/* Search Section */}
        <div className="bg-white/10 backdrop-blur-lg rounded-2xl p-6 mb-6 border border-white/20">
          <h2 className="text-xl font-bold mb-4">🔍 Search Inside Video</h2>

          <div className="flex gap-3">
            <input
              type="text"
              placeholder={isReady ? "Search for anything in the video..." : "Upload a video first..."}
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyPress={(e) => e.key === 'Enter' && handleSearch()}
              disabled={!isReady}
              className="flex-1 px-5 py-3 bg-white/20 rounded-lg placeholder-white/50 focus:outline-none focus:ring-2 focus:ring-blue-400 disabled:opacity-40"
            />
            <button
              onClick={handleSearch}
              disabled={searching || !isReady}
              className="px-6 py-3 bg-gradient-to-r from-green-500 to-blue-500 hover:from-green-600 hover:to-blue-600 rounded-lg disabled:opacity-50 transition"
            >
              {searching ? '...' : 'Search'}
            </button>
          </div>

          {/* Results */}
          {results.length > 0 && (
            <div className="mt-5 space-y-3">
              <h3 className="font-semibold text-gray-300">{results.length} results found:</h3>
              {results.map((result, idx) => (
                <div
                  key={idx}
                  onClick={() => jumpToTimestamp(result.timestamp)}
                  className="bg-white/10 hover:bg-white/20 p-4 rounded-xl cursor-pointer transition group border border-white/10"
                >
                  <div className="flex justify-between items-center mb-1">
                    <span className="text-blue-300 font-mono text-sm font-bold">
                      ▶ {formatTime(result.timestamp)}
                    </span>
                    <div className="flex gap-2">
                      <span className="text-xs bg-purple-500/40 px-2 py-0.5 rounded-full">
                        {result.source}
                      </span>
                      <span className="text-xs bg-blue-500/40 px-2 py-0.5 rounded-full">
                        {(result.relevance_score * 100).toFixed(0)}% match
                      </span>
                    </div>
                  </div>
                  <p className="text-gray-200 text-sm group-hover:text-white transition">
  {result.text}
</p>

{result.source === 'visual' && (
  <div className="mt-2 overflow-hidden rounded-lg max-h-0 group-hover:max-h-96 transition-all duration-500">
  <img 
    src={`http://localhost:8000/api/frame/${videoHash}/${result.timestamp}`}
    alt={`Frame at ${formatTime(result.timestamp)}`}
    className="w-full object-contain rounded-lg bg-black"
    onError={(e) => e.target.style.display='none'}
  />
</div>
)}
                </div>
              ))}
            </div>
          )}

          {results.length === 0 && !searching && query && isReady && (
            <p className="mt-4 text-gray-400 text-sm">No results found. Try a different query.</p>
          )}
        </div>

        {/* Chat Section */}
        <div className="bg-white/10 backdrop-blur-lg rounded-2xl p-6 border border-white/20">
          <h2 className="text-xl font-bold mb-4">💬 Chat with Video</h2>

          <div className="flex gap-3">
            <input
              type="text"
              placeholder={isReady ? "Ask anything about the video..." : "Upload a video first..."}
              value={chatQuery}
              onChange={(e) => setChatQuery(e.target.value)}
              onKeyPress={(e) => e.key === 'Enter' && handleChat()}
              disabled={!isReady}
              className="flex-1 px-5 py-3 bg-white/20 rounded-lg placeholder-white/50 focus:outline-none focus:ring-2 focus:ring-purple-400 disabled:opacity-40"
            />
            <button
              onClick={handleChat}
              disabled={chatLoading || !isReady}
              className="px-6 py-3 bg-gradient-to-r from-purple-500 to-pink-500 hover:from-purple-600 hover:to-pink-600 rounded-lg disabled:opacity-50 transition"
            >
              {chatLoading ? '...' : 'Ask'}
            </button>
          </div>

          {chatResponse && (
            <div className="mt-4 bg-black/30 p-5 rounded-xl border border-white/10">
              <p className="text-gray-200 whitespace-pre-wrap text-sm leading-relaxed">
                {chatResponse}
              </p>
            </div>
          )}
        </div>

        
<div className="bg-white/10 backdrop-blur-lg rounded-2xl p-6 border border-white/20 mt-6">
  <div className="flex justify-between items-center mb-4">
    <h2 className="text-xl font-bold">📑 Auto Chapters</h2>
    <button
      onClick={loadChapters}
      disabled={chaptersLoading || !isReady}
      className="px-4 py-2 bg-gradient-to-r from-yellow-500 to-orange-500 hover:from-yellow-600 hover:to-orange-600 rounded-lg disabled:opacity-50 transition text-sm"
    >
      {chaptersLoading ? 'Generating...' : 'Generate Chapters'}
    </button>
  </div>

  {chapters.length > 0 && (
    <div className="space-y-2">
      {chapters.map((chapter, idx) => (
        <div
          key={idx}
          onClick={() => jumpToTimestamp(chapter.start)}
          className="bg-white/10 hover:bg-white/20 p-4 rounded-xl cursor-pointer transition border border-white/10 group"
        >
          <div className="flex justify-between items-center mb-1">
            <span className="font-semibold text-yellow-300 group-hover:text-yellow-200">
              {idx + 1}. {chapter.title}
            </span>
            <span className="text-xs text-gray-400 font-mono">
              {formatTime(chapter.start)} - {formatTime(chapter.end)}
            </span>
          </div>
          <p className="text-gray-300 text-sm">{chapter.summary}</p>
        </div>
      ))}
    </div>
  )}

  {chapters.length === 0 && !chaptersLoading && isReady && (
    <p className="text-gray-400 text-sm">Click "Generate Chapters" to auto-divide video into topics.</p>
  )}
</div>

      </div>
    </div>
  )
}

export default App