import { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { FileText, X, Copy, Check, Star } from 'lucide-react'

export default function DocumentViewer({ source, onClose }) {
  const [copied, setCopied] = useState(false)

  const copyText = () => {
    navigator.clipboard.writeText(source.text || '').then(() => {
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    })
  }

  if (!source) {
    return (
      <div
        className="h-full flex flex-col items-center justify-center text-center gap-3 rounded-2xl p-8"
        style={{
          background: 'rgba(255,255,255,0.03)',
          border: '1px solid rgba(255,255,255,0.07)',
        }}
      >
        <div
          className="w-14 h-14 rounded-2xl flex items-center justify-center"
          style={{
            background: 'rgba(255,255,255,0.03)',
            border: '2px dashed rgba(255,255,255,0.1)',
          }}
        >
          <FileText className="w-7 h-7" style={{ color: 'rgba(255,255,255,0.15)' }} />
        </div>
        <div>
          <p className="text-sm font-semibold" style={{ color: 'rgba(255,255,255,0.4)' }}>No Source Selected</p>
          <p className="text-xs mt-1" style={{ color: 'rgba(255,255,255,0.2)' }}>
            Click a citation in the chat to view its source context here.
          </p>
        </div>
      </div>
    )
  }

  const relevancePercent = source.score ? Math.min(Math.round(source.score * 100), 100) : null
  const relevanceColor =
    !relevancePercent       ? 'rgba(148,163,184,0.6)' :
    relevancePercent >= 80  ? '#4ade80' :
    relevancePercent >= 60  ? '#fbbf24' : '#f87171'
  const relevanceGlow =
    !relevancePercent       ? 'transparent' :
    relevancePercent >= 80  ? 'rgba(74,222,128,0.4)' :
    relevancePercent >= 60  ? 'rgba(251,191,36,0.4)' : 'rgba(248,113,113,0.4)'

  return (
    <AnimatePresence mode="wait">
      <motion.div
        key={`${source.document_id}-${source.chunk_index}`}
        initial={{ opacity: 0, x: 16 }}
        animate={{ opacity: 1, x: 0 }}
        exit={{ opacity: 0, x: 16 }}
        transition={{ duration: 0.25, ease: [0.16, 1, 0.3, 1] }}
        className="h-full flex flex-col rounded-2xl overflow-hidden"
        style={{
          background: 'rgba(255,255,255,0.03)',
          border: '1px solid rgba(255,255,255,0.07)',
        }}
      >
        {/* Header */}
        <div
          className="px-5 py-4"
          style={{
            background: 'linear-gradient(135deg, rgba(99,102,241,0.12), rgba(217,70,239,0.08))',
            borderBottom: '1px solid rgba(255,255,255,0.07)',
          }}
        >
          <div className="flex items-start justify-between gap-2">
            <div className="flex items-center gap-2.5">
              <div
                className="w-8 h-8 rounded-lg flex items-center justify-center"
                style={{
                  background: 'rgba(99,102,241,0.2)',
                  border: '1px solid rgba(99,102,241,0.3)',
                }}
              >
                <FileText className="w-4 h-4" style={{ color: '#818cf8' }} />
              </div>
              <div>
                <h3 className="text-sm font-semibold" style={{ color: 'rgba(255,255,255,0.9)' }}>Source Reference</h3>
                <p className="text-xs mt-0.5" style={{ color: 'rgba(255,255,255,0.4)' }}>
                  Doc {source.document_id.substring(0, 8)}… · Chunk #{source.chunk_index}
                </p>
              </div>
            </div>
            <button
              onClick={onClose}
              className="p-1.5 rounded-lg transition-all"
              style={{ color: 'rgba(255,255,255,0.35)' }}
              onMouseEnter={e => {
                e.currentTarget.style.background = 'rgba(255,255,255,0.08)'
                e.currentTarget.style.color = 'rgba(255,255,255,0.7)'
              }}
              onMouseLeave={e => {
                e.currentTarget.style.background = 'transparent'
                e.currentTarget.style.color = 'rgba(255,255,255,0.35)'
              }}
            >
              <X className="w-4 h-4" />
            </button>
          </div>

          {/* Relevance score */}
          {relevancePercent != null && (
            <div className="mt-3">
              <div className="flex items-center justify-between mb-1.5">
                <div className="flex items-center gap-1.5">
                  <Star className="w-3 h-3" style={{ color: '#fbbf24' }} />
                  <span className="text-xs font-medium" style={{ color: 'rgba(255,255,255,0.5)' }}>Relevance</span>
                </div>
                <span
                  className="text-xs font-bold"
                  style={{ color: relevanceColor, textShadow: `0 0 8px ${relevanceGlow}` }}
                >
                  {relevancePercent}%
                </span>
              </div>
              <div className="w-full rounded-full h-1.5 overflow-hidden" style={{ background: 'rgba(255,255,255,0.08)' }}>
                <motion.div
                  initial={{ width: 0 }}
                  animate={{ width: `${relevancePercent}%` }}
                  transition={{ delay: 0.2, duration: 0.7, ease: 'easeOut' }}
                  className="h-full rounded-full"
                  style={{
                    background: `linear-gradient(90deg, ${relevanceColor}, ${relevanceColor}bb)`,
                    boxShadow: `0 0 8px ${relevanceGlow}`,
                  }}
                />
              </div>
            </div>
          )}
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto p-5">
          <div className="relative">
            {/* Gradient left border */}
            <div
              className="absolute left-0 top-0 bottom-0 w-1 rounded-full"
              style={{ background: 'linear-gradient(to bottom, #6366f1, #d946ef)' }}
            />
            <blockquote className="pl-5 text-sm leading-relaxed" style={{ color: 'rgba(255,255,255,0.72)' }}>
              {source.text || 'Source text could not be loaded.'}
            </blockquote>
          </div>
        </div>

        {/* Footer */}
        <div
          className="px-5 py-3 flex items-center justify-between"
          style={{
            borderTop: '1px solid rgba(255,255,255,0.06)',
            background: 'rgba(0,0,0,0.2)',
          }}
        >
          <span className="text-xs" style={{ color: 'rgba(255,255,255,0.25)' }}>
            {source.text ? `${source.text.length.toLocaleString()} chars` : '—'}
          </span>
          <button
            onClick={copyText}
            className="flex items-center gap-1.5 text-xs py-1.5 px-3 rounded-lg transition-all duration-200"
            style={{ color: copied ? '#4ade80' : 'rgba(255,255,255,0.35)' }}
            onMouseEnter={e => { if (!copied) {
              e.currentTarget.style.background = 'rgba(99,102,241,0.12)'
              e.currentTarget.style.color = '#a5b4fc'
            }}}
            onMouseLeave={e => { if (!copied) {
              e.currentTarget.style.background = 'transparent'
              e.currentTarget.style.color = 'rgba(255,255,255,0.35)'
            }}}
          >
            {copied
              ? <><Check className="w-3.5 h-3.5" /><span>Copied!</span></>
              : <><Copy className="w-3.5 h-3.5" /><span>Copy text</span></>
            }
          </button>
        </div>
      </motion.div>
    </AnimatePresence>
  )
}
