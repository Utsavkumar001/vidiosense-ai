import { useState, useRef, useEffect } from 'react'
import axios from 'axios'

function App() {
  const [videoFile, setVideoFile] = useState(null)
  const [videoHash, setVideoHash] = useState(null)
  const [uploading, setUploading] = useState(false)
  const [processing, setProcessing] = useState(false)
  const [query, setQuery] = useState('')
  const [results, setResults] = useState([])
  const [searching, setSearching] = useState(false)
  const [chatQuery, setChatQuery] = useState('')
  const [chatResponse, setChatResponse] = useState('')
  
  const videoRef = useRef(null)
  const fileInputRef = useRef(null)

  const API_BASE = 'http://localhost:8000/api'

  // Upload video
  const handleUpload = async () => {
    if (!videoFile) {
      alert('Please select a video file')
      return
    }

    setUploading(true)

    const formData = new FormData()
    formData.append('file', videoFile)

    try {
      const res = await axios.post(`${API_BASE}/upload-video`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      })

      setVideoHash(res.data.video_hash)
      
      if (res.data.status === 'processing') {
        setProcessing(true)
        alert('Video uploaded! Processing started...')
        checkProcessingStatus(res.data.video_hash)
      } else if (res.data.status === 'ready') {
        alert('Video ready! You can search now.')
      }

    } catch (error) {
      console.error(error)
      alert('Upload failed: ' + error.message)
    } finally {
      setUploading(false)
    }
  }

  // Check processing status
  const checkProcessingStatus = async (hash) => {
    let alreadyNotified = false  // ADD THIS FLAG
    
    const interval = setInterval(async () => {
      try {
        const res = await axios.get(`${API_BASE}/video-status/${hash}`)
        
        if (res.data.status === 'completed' && !alreadyNotified) {
          alreadyNotified = true   // SET FLAG BEFORE CLEARING
          clearInterval(interval)
          setProcessing(false)
          alert('Video processing completed! You can now search.')
        } else if (res.data.status === 'failed' && !alreadyNotified) {
          alreadyNotified = true
          clearInterval(interval)
          setProcessing(false)
          alert('Processing failed: ' + res.data.error)
        }
      } catch (error) {
        clearInterval(interval)
      }
    }, 3000)
  }

  // Search video
  const handleSearch = async () => {
    if (!query || !videoHash) {
      alert('Please upload a video and enter a search query')
      return
    }

    setSearching(true)

    try {
      const res = await axios.get(`${API_BASE}/search`, {
        params: { query, video_hash: videoHash, top_k: 5 }
      })

      setResults(res.data.results)
    } catch (error) {
      console.error(error)
      alert('Search failed: ' + error.message)
    } finally {
      setSearching(false)
    }
  }

  // Jump to timestamp
  const jumpToTimestamp = (timestamp) => {
    if (videoRef.current) {
      videoRef.current.currentTime = timestamp
      videoRef.current.play()
    }
  }

  // Chat with video
  const handleChat = async () => {
    if (!chatQuery || !videoHash) {
      alert('Please enter a question')
      return
    }

    try {
      const res = await axios.post(`${API_BASE}/chat`, null, {
        params: { query: chatQuery, video_hash: videoHash }
      })

      setChatResponse(res.data.answer)
    } catch (error) {
      console.error(error)
      alert('Chat failed: ' + error.message)
    }
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-indigo-900 via-purple-900 to-pink-900 text-white">
      <div className="max-w-7xl mx-auto p-8">
        
        {/* Header */}
        <div className="text-center mb-12">
          <h1 className="text-6xl font-bold mb-4 bg-clip-text text-transparent bg-gradient-to-r from-blue-400 to-pink-400">
            VidioSense AI
          </h1>
          <p className="text-xl text-gray-300">
            Semantic Video Intelligence Engine
          </p>
        </div>

        {/* Upload Section */}
        <div className="bg-white/10 backdrop-blur-lg rounded-2xl p-8 mb-8 border border-white/20">
          <h2 className="text-2xl font-bold mb-4">📤 Upload Video</h2>
          
          <input
            ref={fileInputRef}
            type="file"
            accept="video/*"
            onChange={(e) => setVideoFile(e.target.files[0])}
            className="hidden"
          />
          
          <div className="flex gap-4">
            <button
              onClick={() => fileInputRef.current?.click()}
              className="px-6 py-3 bg-white/20 hover:bg-white/30 rounded-lg transition"
            >
              {videoFile ? videoFile.name : 'Choose Video'}
            </button>
            
            <button
              onClick={handleUpload}
              disabled={!videoFile || uploading}
              className="px-6 py-3 bg-gradient-to-r from-blue-500 to-purple-500 hover:from-blue-600 hover:to-purple-600 rounded-lg disabled:opacity-50 transition"
            >
              {uploading ? 'Uploading...' : 'Upload & Process'}
            </button>
          </div>

          {processing && (
            <div className="mt-4 text-yellow-300">
              ⏳ Processing video... This may take a few minutes.
            </div>
          )}
        </div>

        {/* Video Player */}
        {videoFile && (
          <div className="bg-white/10 backdrop-blur-lg rounded-2xl p-8 mb-8 border border-white/20">
            <h2 className="text-2xl font-bold mb-4">🎥 Video Player</h2>
            <video
              ref={videoRef}
              src={URL.createObjectURL(videoFile)}
              controls
              className="w-full rounded-lg"
            />
          </div>
        )}

        {/* Search Section */}
        <div className="bg-white/10 backdrop-blur-lg rounded-2xl p-8 mb-8 border border-white/20">
          <h2 className="text-2xl font-bold mb-4">🔍 Search Inside Video</h2>
          
          <div className="flex gap-4 mb-6">
            <input
              type="text"
              placeholder="Search for anything in the video..."
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyPress={(e) => e.key === 'Enter' && handleSearch()}
              className="flex-1 px-6 py-3 bg-white/20 rounded-lg placeholder-white/60 focus:outline-none focus:ring-2 focus:ring-blue-400"
            />
            
            <button
              onClick={handleSearch}
              disabled={searching || !videoHash}
              className="px-8 py-3 bg-gradient-to-r from-green-500 to-blue-500 hover:from-green-600 hover:to-blue-600 rounded-lg disabled:opacity-50 transition"
            >
              {searching ? 'Searching...' : 'Search'}
            </button>
          </div>

          {/* Results */}
          {results.length > 0 && (
            <div className="space-y-3">
              <h3 className="text-lg font-semibold mb-3">Results:</h3>
              {results.map((result, idx) => (
                <div
                  key={idx}
                  onClick={() => jumpToTimestamp(result.timestamp)}
                  className="bg-white/10 hover:bg-white/20 p-4 rounded-lg cursor-pointer transition group"
                >
                  <div className="flex justify-between items-start mb-2">
                    <span className="text-blue-300 font-mono text-sm">
                      {Math.floor(result.timestamp / 60)}:{String(Math.floor(result.timestamp % 60)).padStart(2, '0')}
                    </span>
                    <span className="text-xs bg-purple-500/30 px-2 py-1 rounded">
                      {result.source}
                    </span>
                  </div>
                  <p className="text-gray-200 group-hover:text-white transition">
                    {result.text}
                  </p>
                  <div className="mt-2 text-xs text-gray-400">
                    Relevance: {(result.relevance_score * 100).toFixed(1)}%
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Chat Section */}
        <div className="bg-white/10 backdrop-blur-lg rounded-2xl p-8 border border-white/20">
          <h2 className="text-2xl font-bold mb-4">💬 Chat with Video</h2>
          
          <div className="flex gap-4 mb-4">
            <input
              type="text"
              placeholder="Ask anything about the video..."
              value={chatQuery}
              onChange={(e) => setChatQuery(e.target.value)}
              onKeyPress={(e) => e.key === 'Enter' && handleChat()}
              className="flex-1 px-6 py-3 bg-white/20 rounded-lg placeholder-white/60 focus:outline-none focus:ring-2 focus:ring-purple-400"
            />
            
            <button
              onClick={handleChat}
              disabled={!videoHash}
              className="px-8 py-3 bg-gradient-to-r from-purple-500 to-pink-500 hover:from-purple-600 hover:to-pink-600 rounded-lg disabled:opacity-50 transition"
            >
              Ask
            </button>
          </div>

          {chatResponse && (
            <div className="bg-black/30 p-6 rounded-lg">
              <p className="text-gray-200 whitespace-pre-wrap">{chatResponse}</p>
            </div>
          )}
        </div>

      </div>
    </div>
  )
}

export default App