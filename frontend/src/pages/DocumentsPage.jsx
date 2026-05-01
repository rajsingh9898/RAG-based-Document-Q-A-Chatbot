import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import Navbar from '../components/Navbar'
import DocumentUpload from '../components/DocumentUpload'
import DocumentList from '../components/DocumentList'
import { documentsAPI } from '../services/api'
import { motion } from 'framer-motion'
import { Files, HardDrive, Layers } from 'lucide-react'

function StatChip({ icon: Icon, label, value, color, glow }) {
  return (
    <motion.div
      whileHover={{ scale: 1.03, y: -2 }}
      className="flex items-center gap-2.5 px-4 py-3 rounded-xl"
      style={{
        background: 'rgba(255,255,255,0.04)',
        border: '1px solid rgba(255,255,255,0.08)',
        backdropFilter: 'blur(12px)',
      }}
    >
      <div
        className="w-8 h-8 rounded-lg flex items-center justify-center flex-shrink-0"
        style={{ background: color.bg, border: `1px solid ${color.border}`, boxShadow: glow ? `0 0 12px ${glow}` : 'none' }}
      >
        <Icon className="w-4 h-4" style={{ color: color.icon }} />
      </div>
      <div>
        <p className="text-xs font-medium" style={{ color: 'rgba(255,255,255,0.35)' }}>{label}</p>
        <p className="text-lg font-bold leading-none mt-0.5" style={{ color: 'rgba(255,255,255,0.9)' }}>{value}</p>
      </div>
    </motion.div>
  )
}

function PageSkeleton() {
  return (
    <div className="min-h-screen bg-page">
      <div className="h-16" style={{ background: 'rgba(8,11,20,0.75)', borderBottom: '1px solid rgba(255,255,255,0.07)' }} />
      <div className="container mx-auto px-4 py-8 max-w-5xl">
        <div className="skeleton h-10 w-48 rounded-xl mb-8" />
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="skeleton h-64 rounded-2xl" />
          <div className="skeleton h-64 rounded-2xl" />
        </div>
      </div>
    </div>
  )
}

export default function DocumentsPage() {
  const { user, loading } = useAuth()
  const navigate = useNavigate()
  const [documents, setDocuments] = useState([])
  const [docsLoading, setDocsLoading] = useState(true)

  useEffect(() => {
    if (!loading && !user) navigate('/login')
  }, [user, loading, navigate])

  useEffect(() => {
    if (user) loadDocuments()
  }, [user])

  const loadDocuments = async () => {
    setDocsLoading(true)
    try {
      const data = await documentsAPI.getDocuments()
      setDocuments(data)
    } catch (err) {
      console.error('Error loading documents:', err)
    } finally {
      setDocsLoading(false)
    }
  }

  const totalChunks = documents.reduce((acc, d) => acc + (d.chunk_count || 0), 0)
  const totalSize   = documents.reduce((acc, d) => acc + (d.file_size || 0), 0)
  const formatSize  = (b) => b < 1024 * 1024 ? (b / 1024).toFixed(0) + ' KB' : (b / (1024 * 1024)).toFixed(1) + ' MB'

  if (loading) return <PageSkeleton />
  if (!user)   return null

  return (
    <div className="min-h-screen bg-page">
      <Navbar />

      <div className="container mx-auto px-4 py-8 max-w-5xl">

        {/* Page header */}
        <motion.div
          initial={{ opacity: 0, y: -10 }}
          animate={{ opacity: 1, y: 0 }}
          className="mb-8"
        >
          {/* Gradient header bar */}
          <div
            className="flex items-center gap-3 mb-2 p-5 rounded-2xl"
            style={{
              background: 'linear-gradient(135deg, rgba(99,102,241,0.12), rgba(217,70,239,0.08))',
              border: '1px solid rgba(99,102,241,0.2)',
            }}
          >
            <div
              className="w-11 h-11 rounded-xl flex items-center justify-center flex-shrink-0"
              style={{
                background: 'linear-gradient(135deg, #6366f1, #d946ef)',
                boxShadow: '0 0 24px rgba(99,102,241,0.5)',
              }}
            >
              <Files className="w-5 h-5 text-white" />
            </div>
            <div>
              <h1 className="text-2xl font-bold" style={{ color: 'rgba(255,255,255,0.95)' }}>Documents</h1>
              <p className="text-sm" style={{ color: 'rgba(255,255,255,0.4)' }}>Upload and manage your knowledge base</p>
            </div>
          </div>

          {/* Stats row */}
          {documents.length > 0 && (
            <motion.div
              initial={{ opacity: 0, y: 6 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.1 }}
              className="flex flex-wrap gap-3 mt-4"
            >
              <StatChip
                icon={Files}
                label="Documents"
                value={documents.length}
                color={{ bg: 'rgba(99,102,241,0.15)', border: 'rgba(99,102,241,0.3)', icon: '#818cf8' }}
                glow="rgba(99,102,241,0.3)"
              />
              <StatChip
                icon={Layers}
                label="Total Chunks"
                value={totalChunks.toLocaleString()}
                color={{ bg: 'rgba(217,70,239,0.12)', border: 'rgba(217,70,239,0.25)', icon: '#e879f9' }}
                glow="rgba(217,70,239,0.25)"
              />
              <StatChip
                icon={HardDrive}
                label="Total Size"
                value={totalSize > 0 ? formatSize(totalSize) : '—'}
                color={{ bg: 'rgba(34,211,238,0.1)', border: 'rgba(34,211,238,0.2)', icon: '#22d3ee' }}
                glow="rgba(34,211,238,0.2)"
              />
            </motion.div>
          )}
        </motion.div>

        {/* Content grid */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <motion.div
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.15 }}
          >
            <DocumentUpload onUpload={loadDocuments} />
          </motion.div>

          <motion.div
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.25 }}
          >
            {docsLoading ? (
              <div className="card space-y-3">
                <div className="skeleton h-5 w-32 rounded" />
                {[...Array(3)].map((_, i) => (
                  <div key={i} className="skeleton h-16 rounded-xl" />
                ))}
              </div>
            ) : (
              <DocumentList documents={documents} onDelete={loadDocuments} />
            )}
          </motion.div>
        </div>
      </div>
    </div>
  )
}
