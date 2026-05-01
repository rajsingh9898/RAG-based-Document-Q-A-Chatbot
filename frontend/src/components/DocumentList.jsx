import { useState } from 'react'
import { FileText, Trash2, Calendar, HardDrive, Layers, AlertTriangle, X, Check } from 'lucide-react'
import { documentsAPI } from '../services/api'
import { motion, AnimatePresence } from 'framer-motion'

const FILE_TYPE_CONFIG = {
  pdf:  { color: '#f87171', bg: 'rgba(239,68,68,0.12)',  border: 'rgba(239,68,68,0.25)'  },
  docx: { color: '#60a5fa', bg: 'rgba(59,130,246,0.12)', border: 'rgba(59,130,246,0.25)' },
  txt:  { color: '#94a3b8', bg: 'rgba(148,163,184,0.08)', border: 'rgba(148,163,184,0.18)' },
}

function getExt(filename) {
  return filename?.split('.').pop()?.toLowerCase() || 'txt'
}

function formatDate(dateString) {
  return new Date(dateString).toLocaleDateString('en-US', {
    year: 'numeric', month: 'short', day: 'numeric'
  })
}

function formatSize(bytes) {
  if (!bytes) return '—'
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
}

function DocumentCard({ doc, onDelete, index }) {
  const [confirming, setConfirming] = useState(false)
  const [deleting, setDeleting]     = useState(false)
  const ext = getExt(doc.filename)
  const typeConfig = FILE_TYPE_CONFIG[ext] || FILE_TYPE_CONFIG.txt

  const handleDelete = async () => {
    setDeleting(true)
    try {
      await documentsAPI.deleteDocument(doc.id)
      onDelete()
    } catch (err) {
      console.error('Delete error:', err)
      setDeleting(false)
      setConfirming(false)
    }
  }

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, x: -20, height: 0, marginBottom: 0 }}
      transition={{ delay: index * 0.05, duration: 0.3, ease: [0.16, 1, 0.3, 1] }}
      layout
      className="group flex items-center gap-3 p-4 rounded-xl transition-all duration-250"
      style={{
        background: 'rgba(255,255,255,0.03)',
        border: '1px solid rgba(255,255,255,0.06)',
        cursor: 'default',
      }}
      onMouseEnter={e => {
        e.currentTarget.style.background = 'rgba(255,255,255,0.06)'
        e.currentTarget.style.borderColor = 'rgba(99,102,241,0.2)'
        e.currentTarget.style.transform = 'translateY(-1px)'
        e.currentTarget.style.boxShadow = '0 8px 24px rgba(0,0,0,0.2)'
      }}
      onMouseLeave={e => {
        e.currentTarget.style.background = 'rgba(255,255,255,0.03)'
        e.currentTarget.style.borderColor = 'rgba(255,255,255,0.06)'
        e.currentTarget.style.transform = 'translateY(0)'
        e.currentTarget.style.boxShadow = 'none'
      }}
    >
      {/* File icon */}
      <div
        className="w-10 h-10 rounded-xl flex items-center justify-center flex-shrink-0"
        style={{ background: typeConfig.bg, border: `1px solid ${typeConfig.border}` }}
      >
        <FileText className="w-5 h-5" style={{ color: typeConfig.color }} />
      </div>

      {/* Info */}
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2 mb-1">
          <p className="text-sm font-semibold truncate" style={{ color: 'rgba(255,255,255,0.85)' }}>
            {doc.filename}
          </p>
          <span
            className="inline-flex items-center px-1.5 py-0.5 rounded-full text-xs font-bold hidden sm:inline-flex flex-shrink-0"
            style={{ background: typeConfig.bg, border: `1px solid ${typeConfig.border}`, color: typeConfig.color }}
          >
            {ext.toUpperCase()}
          </span>
        </div>
        <div className="flex items-center gap-3 text-xs flex-wrap" style={{ color: 'rgba(255,255,255,0.3)' }}>
          <span className="flex items-center gap-1">
            <Calendar className="w-3 h-3" />
            {formatDate(doc.uploaded_at)}
          </span>
          <span className="flex items-center gap-1">
            <HardDrive className="w-3 h-3" />
            {formatSize(doc.file_size)}
          </span>
          <span className="flex items-center gap-1">
            <Layers className="w-3 h-3" />
            {doc.chunk_count} chunks
          </span>
        </div>
      </div>

      {/* Delete / confirm */}
      <div className="flex-shrink-0">
        <AnimatePresence mode="wait">
          {!confirming ? (
            <motion.button
              key="delete-btn"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              onClick={() => setConfirming(true)}
              className="p-2 rounded-lg transition-all opacity-0 group-hover:opacity-100"
              style={{ color: 'rgba(255,255,255,0.25)' }}
              onMouseEnter={e => {
                e.currentTarget.style.color = '#f87171'
                e.currentTarget.style.background = 'rgba(239,68,68,0.12)'
              }}
              onMouseLeave={e => {
                e.currentTarget.style.color = 'rgba(255,255,255,0.25)'
                e.currentTarget.style.background = 'transparent'
              }}
              title="Delete document"
            >
              <Trash2 className="w-4 h-4" />
            </motion.button>
          ) : (
            <motion.div
              key="confirm"
              initial={{ opacity: 0, scale: 0.9 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.9 }}
              className="flex items-center gap-1.5 rounded-xl px-2 py-1"
              style={{ background: 'rgba(239,68,68,0.12)', border: '1px solid rgba(239,68,68,0.25)' }}
            >
              <AlertTriangle className="w-3.5 h-3.5 flex-shrink-0" style={{ color: '#f87171' }} />
              <span className="text-xs font-medium hidden sm:inline" style={{ color: '#fca5a5' }}>Delete?</span>
              <button
                onClick={handleDelete}
                disabled={deleting}
                className="p-1 rounded-lg transition-colors disabled:opacity-50"
                style={{ background: 'rgba(239,68,68,0.7)', color: '#fff' }}
                onMouseEnter={e => e.currentTarget.style.background = 'rgba(239,68,68,0.9)'}
                onMouseLeave={e => e.currentTarget.style.background = 'rgba(239,68,68,0.7)'}
                title="Confirm delete"
              >
                <Check className="w-3 h-3" />
              </button>
              <button
                onClick={() => setConfirming(false)}
                className="p-1 rounded-lg border transition-colors"
                style={{
                  background: 'rgba(255,255,255,0.05)',
                  border: '1px solid rgba(255,255,255,0.1)',
                  color: 'rgba(255,255,255,0.5)',
                }}
                onMouseEnter={e => {
                  e.currentTarget.style.background = 'rgba(255,255,255,0.1)'
                  e.currentTarget.style.color = 'rgba(255,255,255,0.8)'
                }}
                onMouseLeave={e => {
                  e.currentTarget.style.background = 'rgba(255,255,255,0.05)'
                  e.currentTarget.style.color = 'rgba(255,255,255,0.5)'
                }}
                title="Cancel"
              >
                <X className="w-3 h-3" />
              </button>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </motion.div>
  )
}

export default function DocumentList({ documents, onDelete }) {
  return (
    <div className="card">
      <div className="flex items-center justify-between mb-5">
        <div className="flex items-center gap-2">
          <div
            className="w-8 h-8 rounded-lg flex items-center justify-center"
            style={{ background: 'rgba(99,102,241,0.15)', border: '1px solid rgba(99,102,241,0.25)' }}
          >
            <FileText className="w-4 h-4" style={{ color: '#818cf8' }} />
          </div>
          <h2 className="text-base font-semibold" style={{ color: 'rgba(255,255,255,0.9)' }}>
            Your Documents
          </h2>
        </div>
        {documents.length > 0 && (
          <span
            className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-semibold"
            style={{ background: 'rgba(99,102,241,0.15)', border: '1px solid rgba(99,102,241,0.25)', color: '#a5b4fc' }}
          >
            {documents.length} file{documents.length > 1 ? 's' : ''}
          </span>
        )}
      </div>

      {documents.length === 0 ? (
        <div className="text-center py-12">
          <div
            className="w-14 h-14 mx-auto rounded-2xl flex items-center justify-center mb-3"
            style={{
              background: 'rgba(255,255,255,0.03)',
              border: '2px dashed rgba(255,255,255,0.1)',
            }}
          >
            <FileText className="w-7 h-7" style={{ color: 'rgba(255,255,255,0.15)' }} />
          </div>
          <p className="text-sm font-medium" style={{ color: 'rgba(255,255,255,0.4)' }}>No documents uploaded yet</p>
          <p className="text-xs mt-1" style={{ color: 'rgba(255,255,255,0.2)' }}>Upload a document to get started</p>
        </div>
      ) : (
        <div className="space-y-2 max-h-[480px] overflow-y-auto pr-0.5">
          <AnimatePresence initial={false}>
            {documents.map((doc, i) => (
              <DocumentCard
                key={doc.id}
                doc={doc}
                index={i}
                onDelete={onDelete}
              />
            ))}
          </AnimatePresence>
        </div>
      )}
    </div>
  )
}
