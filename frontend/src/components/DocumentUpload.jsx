import { useState, useRef } from 'react'
import {
  Upload, FileText, CheckCircle2, AlertCircle, X,
  File, Loader2, UploadCloud
} from 'lucide-react'
import { documentsAPI } from '../services/api'
import { motion, AnimatePresence } from 'framer-motion'

const FILE_TYPES = {
  'application/pdf':                                                          { label: 'PDF',  color: '#f87171',  bg: 'rgba(239,68,68,0.15)',  glow: 'rgba(239,68,68,0.3)'  },
  'application/vnd.openxmlformats-officedocument.wordprocessingml.document': { label: 'DOCX', color: '#60a5fa',  bg: 'rgba(59,130,246,0.15)', glow: 'rgba(59,130,246,0.3)' },
  'text/plain':                                                               { label: 'TXT',  color: '#94a3b8',  bg: 'rgba(148,163,184,0.1)', glow: 'rgba(148,163,184,0.2)'},
}

const FILE_BADGES = [
  { label: 'PDF',  color: '#f87171',  bg: 'rgba(239,68,68,0.12)',  border: 'rgba(239,68,68,0.25)'  },
  { label: 'DOCX', color: '#60a5fa',  bg: 'rgba(59,130,246,0.12)', border: 'rgba(59,130,246,0.25)' },
  { label: 'TXT',  color: '#94a3b8',  bg: 'rgba(148,163,184,0.08)', border: 'rgba(148,163,184,0.2)' },
]

function formatSize(bytes) {
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
}

export default function DocumentUpload({ onUpload }) {
  const [dragActive, setDragActive]     = useState(false)
  const [uploading, setUploading]       = useState(false)
  const [progress, setProgress]         = useState(0)
  const [uploadStatus, setUploadStatus] = useState(null)
  const [selectedFile, setSelectedFile] = useState(null)
  const inputRef = useRef(null)

  const handleDrag = (e) => {
    e.preventDefault()
    e.stopPropagation()
    setDragActive(e.type === 'dragenter' || e.type === 'dragover')
  }

  const handleDrop = (e) => {
    e.preventDefault()
    e.stopPropagation()
    setDragActive(false)
    const file = e.dataTransfer.files?.[0]
    if (file) handleFile(file)
  }

  const handleChange = (e) => {
    const file = e.target.files?.[0]
    if (file) handleFile(file)
  }

  const handleFile = async (file) => {
    const validTypes = Object.keys(FILE_TYPES)
    if (!validTypes.includes(file.type)) {
      setUploadStatus({ type: 'error', message: 'Invalid file type. Please upload PDF, DOCX, or TXT.' })
      return
    }
    if (file.size > 10 * 1024 * 1024) {
      setUploadStatus({ type: 'error', message: 'File exceeds 10MB limit.' })
      return
    }

    setSelectedFile(file)
    setUploading(true)
    setUploadStatus(null)
    setProgress(0)

    // Simulate progress
    const progressInterval = setInterval(() => {
      setProgress(p => {
        if (p >= 85) { clearInterval(progressInterval); return p }
        return p + Math.random() * 15
      })
    }, 200)

    try {
      await documentsAPI.uploadDocument(file)
      clearInterval(progressInterval)
      setProgress(100)
      setTimeout(() => {
        setUploadStatus({ type: 'success', message: `"${file.name}" uploaded successfully!` })
        setSelectedFile(null)
        setProgress(0)
        onUpload()
      }, 400)
    } catch (error) {
      clearInterval(progressInterval)
      setUploadStatus({
        type: 'error',
        message: error.response?.data?.detail || 'Upload failed. Please try again.',
      })
      setSelectedFile(null)
      setProgress(0)
    } finally {
      setUploading(false)
      if (inputRef.current) inputRef.current.value = ''
    }
  }

  const fileTypeInfo = selectedFile ? FILE_TYPES[selectedFile.type] : null

  return (
    <div className="card">
      <div className="flex items-center gap-2 mb-5">
        <div
          className="w-8 h-8 rounded-lg flex items-center justify-center"
          style={{ background: 'rgba(99,102,241,0.15)', border: '1px solid rgba(99,102,241,0.25)' }}
        >
          <UploadCloud className="w-4 h-4" style={{ color: '#818cf8' }} />
        </div>
        <h2 className="text-base font-semibold" style={{ color: 'rgba(255,255,255,0.9)' }}>
          Upload Document
        </h2>
      </div>

      {/* Drop zone */}
      <div
        onDragEnter={handleDrag}
        onDragLeave={handleDrag}
        onDragOver={handleDrag}
        onDrop={handleDrop}
        onClick={() => !uploading && inputRef.current?.click()}
        className="relative rounded-2xl border-2 border-dashed p-8 text-center cursor-pointer transition-all duration-300"
        style={{
          borderColor: dragActive ? '#6366f1' : 'rgba(255,255,255,0.1)',
          background: dragActive ? 'rgba(99,102,241,0.1)' : 'rgba(255,255,255,0.02)',
          boxShadow: dragActive ? '0 0 30px rgba(99,102,241,0.25), inset 0 0 30px rgba(99,102,241,0.05)' : 'none',
          animation: dragActive ? 'borderPulse 1.5s ease-in-out infinite' : 'none',
          pointerEvents: uploading ? 'none' : 'auto',
          transform: dragActive ? 'scale(1.01)' : 'scale(1)',
        }}
      >
        <input
          ref={inputRef}
          type="file"
          className="hidden"
          accept=".pdf,.docx,.txt"
          onChange={handleChange}
          disabled={uploading}
        />

        <AnimatePresence mode="wait">
          {!uploading && !selectedFile && (
            <motion.div
              key="idle"
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.95 }}
              transition={{ duration: 0.2 }}
            >
              <div
                className="w-14 h-14 mx-auto rounded-2xl flex items-center justify-center mb-4 transition-all"
                style={{
                  background: dragActive ? 'rgba(99,102,241,0.2)' : 'rgba(255,255,255,0.06)',
                  border: dragActive ? '1px solid rgba(99,102,241,0.4)' : '1px solid rgba(255,255,255,0.08)',
                }}
              >
                <Upload
                  className="w-7 h-7 transition-all"
                  style={{ color: dragActive ? '#818cf8' : 'rgba(255,255,255,0.3)' }}
                />
              </div>
              <p className="text-sm font-medium mb-1" style={{ color: dragActive ? '#a5b4fc' : 'rgba(255,255,255,0.65)' }}>
                {dragActive ? 'Drop it here!' : 'Drag & drop your document'}
              </p>
              <p className="text-xs" style={{ color: 'rgba(255,255,255,0.3)' }}>
                or <span style={{ color: '#818cf8', fontWeight: 500 }}>browse files</span> · PDF, DOCX, TXT · max 10MB
              </p>

              {/* File type badges */}
              <div className="flex justify-center gap-2 mt-4">
                {FILE_BADGES.map(({ label, color, bg, border }) => (
                  <span
                    key={label}
                    className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-semibold"
                    style={{ background: bg, border: `1px solid ${border}`, color }}
                  >
                    {label}
                  </span>
                ))}
              </div>
            </motion.div>
          )}

          {uploading && (
            <motion.div
              key="uploading"
              initial={{ opacity: 0, y: 6 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0 }}
              className="space-y-4"
            >
              <div className="flex items-center justify-center gap-3">
                {fileTypeInfo && (
                  <div
                    className="w-10 h-10 rounded-xl flex items-center justify-center"
                    style={{ background: fileTypeInfo.bg }}
                  >
                    <File className="w-5 h-5" style={{ color: fileTypeInfo.color }} />
                  </div>
                )}
                <div className="text-left">
                  <p className="text-sm font-medium truncate max-w-48" style={{ color: 'rgba(255,255,255,0.85)' }}>
                    {selectedFile?.name}
                  </p>
                  <p className="text-xs" style={{ color: 'rgba(255,255,255,0.4)' }}>
                    {selectedFile ? formatSize(selectedFile.size) : ''}
                  </p>
                </div>
              </div>

              {/* Progress bar */}
              <div className="w-full rounded-full h-2 overflow-hidden" style={{ background: 'rgba(255,255,255,0.08)' }}>
                <motion.div
                  className="h-full rounded-full"
                  initial={{ width: '0%' }}
                  animate={{ width: `${Math.min(progress, 100)}%` }}
                  transition={{ ease: 'easeOut', duration: 0.3 }}
                  style={{ background: 'linear-gradient(90deg, #6366f1, #d946ef)' }}
                />
              </div>
              <p className="text-xs" style={{ color: 'rgba(255,255,255,0.5)' }}>
                <Loader2 className="inline w-3 h-3 animate-spin mr-1" />
                Uploading… {Math.round(progress)}%
              </p>
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      {/* Status message */}
      <AnimatePresence>
        {uploadStatus && (
          <motion.div
            initial={{ opacity: 0, y: -4, height: 0 }}
            animate={{ opacity: 1, y: 0, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
            className="mt-4 overflow-hidden"
          >
            <div
              className="flex items-center gap-2.5 p-3.5 rounded-xl border text-sm"
              style={
                uploadStatus.type === 'success'
                  ? { background: 'rgba(34,197,94,0.1)', border: '1px solid rgba(34,197,94,0.25)', color: '#4ade80' }
                  : { background: 'rgba(239,68,68,0.1)', border: '1px solid rgba(239,68,68,0.25)', color: '#f87171' }
              }
            >
              {uploadStatus.type === 'success'
                ? <CheckCircle2 className="w-4 h-4 flex-shrink-0" />
                : <AlertCircle className="w-4 h-4 flex-shrink-0" />
              }
              <p className="flex-1">{uploadStatus.message}</p>
              <button
                onClick={() => setUploadStatus(null)}
                className="flex-shrink-0 opacity-60 hover:opacity-100 transition-opacity"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}
