import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import ChatInterface from '../components/ChatInterface'
import DocumentViewer from '../components/DocumentViewer'
import Navbar from '../components/Navbar'
import { motion, AnimatePresence } from 'framer-motion'
import { Sparkles } from 'lucide-react'

function PageSkeleton() {
  return (
    <div className="min-h-screen flex flex-col" style={{ background: 'transparent' }}>
      <div
        className="h-16"
        style={{ background: 'rgba(8,11,20,0.75)', borderBottom: '1px solid rgba(255,255,255,0.07)' }}
      />
      <div className="flex-1 container mx-auto px-4 py-6 max-w-7xl">
        <div className="flex gap-4" style={{ height: 'calc(100vh - 8rem)' }}>
          <div className="w-56 flex-shrink-0">
            <div className="skeleton h-full rounded-2xl" />
          </div>
          <div className="flex-1 skeleton rounded-2xl" />
        </div>
      </div>
    </div>
  )
}

export default function ChatPage() {
  const { user, loading } = useAuth()
  const navigate = useNavigate()
  const [selectedDocuments, setSelectedDocuments] = useState([])
  const [activeSource, setActiveSource] = useState(null)

  useEffect(() => {
    if (!loading && !user) navigate('/login')
  }, [user, loading, navigate])

  if (loading) return <PageSkeleton />
  if (!user)   return null

  return (
    <div className="min-h-screen flex flex-col bg-page">
      <Navbar />

      <div className="flex-1 container mx-auto px-4 py-4 max-w-7xl overflow-hidden">
        {/* Page title */}
        <div className="flex items-center gap-2 mb-4">
          <div
            className="w-6 h-6 rounded-lg flex items-center justify-center"
            style={{ background: 'linear-gradient(135deg, #6366f1, #d946ef)' }}
          >
            <Sparkles className="w-3.5 h-3.5 text-white" />
          </div>
          <h1 className="text-sm font-semibold" style={{ color: 'rgba(255,255,255,0.5)' }}>
            AI Chat
            {selectedDocuments.length > 0 && (
              <span className="ml-2" style={{ color: '#818cf8' }}>
                · {selectedDocuments.length} doc{selectedDocuments.length > 1 ? 's' : ''} selected
              </span>
            )}
          </h1>
        </div>

        <div className="flex gap-4" style={{ height: 'calc(100vh - 9.5rem)' }}>
          {/* Chat area */}
          <motion.div
            className="min-w-0 flex-1"
            layout
            transition={{ type: 'spring', stiffness: 300, damping: 30 }}
          >
            <ChatInterface
              selectedDocuments={selectedDocuments}
              onDocumentSelect={setSelectedDocuments}
              onSourceClick={setActiveSource}
            />
          </motion.div>

          {/* Source viewer */}
          <AnimatePresence>
            {activeSource && (
              <motion.div
                key="viewer"
                initial={{ opacity: 0, x: 30, width: 0 }}
                animate={{ opacity: 1, x: 0, width: '340px' }}
                exit={{ opacity: 0, x: 30, width: 0 }}
                transition={{ type: 'spring', stiffness: 300, damping: 30 }}
                className="flex-shrink-0 overflow-hidden"
                style={{ width: 340 }}
              >
                <DocumentViewer
                  source={activeSource}
                  onClose={() => setActiveSource(null)}
                />
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      </div>
    </div>
  )
}
