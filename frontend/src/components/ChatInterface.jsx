import { useState, useRef, useEffect } from 'react'
import {
  Send, ThumbsUp, ThumbsDown, FileText,
  Copy, Check, RotateCcw, Sparkles,
  MessageSquare, Lightbulb, BookOpen, HelpCircle, Zap
} from 'lucide-react'
import { chatAPI, feedbackAPI, documentsAPI } from '../services/api'
import ReactMarkdown from 'react-markdown'
import rehypeHighlight from 'rehype-highlight'
import { motion, AnimatePresence } from 'framer-motion'
import VoiceInput from './VoiceInput'

/* ─── Starter prompts shown on empty state ─────────────────────────────── */
const STARTER_PROMPTS = [
  { icon: BookOpen,   label: 'Summarize',   text: 'Summarize the key points of the uploaded documents.', color: '#6366f1' },
  { icon: HelpCircle, label: 'Explain',      text: 'Explain the main concepts covered in these documents.', color: '#d946ef' },
  { icon: Lightbulb,  label: 'Insights',     text: 'What are the most important insights from these documents?', color: '#22d3ee' },
  { icon: Zap,        label: 'Quick Facts',  text: 'Give me 5 quick facts from the documents.', color: '#f59e0b' },
]

/* ─── Streaming word-by-word reveal hook ───────────────────────────────── */
function useStreamingText(fullText, isStreaming) {
  const [displayed, setDisplayed] = useState('')
  useEffect(() => {
    if (!isStreaming || !fullText) {
      setDisplayed(fullText || '')
      return
    }
    setDisplayed('')
    const words = fullText.split(' ')
    let i = 0
    const interval = setInterval(() => {
      if (i >= words.length) { clearInterval(interval); return }
      setDisplayed(prev => prev ? prev + ' ' + words[i] : words[i])
      i++
    }, 22)
    return () => clearInterval(interval)
  }, [fullText, isStreaming])
  return displayed
}

/* ─── Single message component ─────────────────────────────────────────── */
function Message({ message, onFeedback, onSourceClick, isLatestAssistant }) {
  const [copied, setCopied] = useState(false)
  const streamedContent = useStreamingText(
    message.content,
    message.role === 'assistant' && isLatestAssistant
  )

  const copyToClipboard = () => {
    navigator.clipboard.writeText(message.content).then(() => {
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    })
  }

  const isUser = message.role === 'user'
  const timestamp = message.timestamp ? new Date(message.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : null

  return (
    <motion.div
      initial={{ opacity: 0, y: 14 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35, ease: [0.16, 1, 0.3, 1] }}
      className={`flex ${isUser ? 'justify-end' : 'justify-start'} group`}
    >
      {/* Avatar for assistant */}
      {!isUser && (
        <div
          className="flex-shrink-0 w-7 h-7 rounded-full flex items-center justify-center mr-2.5 mt-1"
          style={{
            background: 'linear-gradient(135deg, #6366f1, #d946ef)',
            boxShadow: '0 0 12px rgba(99,102,241,0.5)',
          }}
        >
          <Sparkles className="w-3.5 h-3.5 text-white" />
        </div>
      )}

      <div className={`max-w-[82%] ${isUser ? 'items-end' : 'items-start'} flex flex-col gap-1.5`}>
        <div
          className={`rounded-2xl px-5 py-3.5 ${isUser ? 'rounded-br-sm msg-user' : `rounded-bl-sm msg-assistant ${message.error ? 'border-red-500/30' : ''}`}`}
        >
          {isUser ? (
            <p className="whitespace-pre-wrap text-sm leading-relaxed text-white">{message.content}</p>
          ) : (
            <div className="prose-chat">
              <ReactMarkdown rehypePlugins={[rehypeHighlight]}>
                {streamedContent}
              </ReactMarkdown>
            </div>
          )}

          {/* Assistant footer */}
          {!isUser && !message.error && (
            <div
              className="mt-3 pt-3 flex items-center justify-between gap-2"
              style={{ borderTop: '1px solid rgba(255,255,255,0.07)' }}
            >
              {/* Feedback */}
              <div className="flex items-center gap-1.5">
                <button
                  onClick={() => onFeedback(message.messageId, 'thumbs_up')}
                  className={`p-1.5 rounded-lg transition-all ${
                    message.feedback === 'thumbs_up'
                      ? 'bg-green-500/20 text-green-400'
                      : 'text-white/20 hover:text-green-400 hover:bg-green-500/15'
                  }`}
                  title="Helpful"
                >
                  <ThumbsUp className="w-3.5 h-3.5" />
                </button>
                <button
                  onClick={() => onFeedback(message.messageId, 'thumbs_down')}
                  className={`p-1.5 rounded-lg transition-all ${
                    message.feedback === 'thumbs_down'
                      ? 'bg-red-500/20 text-red-400'
                      : 'text-white/20 hover:text-red-400 hover:bg-red-500/15'
                  }`}
                  title="Not helpful"
                >
                  <ThumbsDown className="w-3.5 h-3.5" />
                </button>
              </div>

              {/* Copy */}
              <button
                onClick={copyToClipboard}
                className="flex items-center gap-1 text-xs transition-colors"
                style={{ color: copied ? '#4ade80' : 'rgba(255,255,255,0.3)' }}
                onMouseEnter={e => { if (!copied) e.currentTarget.style.color = '#a5b4fc' }}
                onMouseLeave={e => { if (!copied) e.currentTarget.style.color = 'rgba(255,255,255,0.3)' }}
                title="Copy response"
              >
                {copied
                  ? <><Check className="w-3 h-3" /><span>Copied!</span></>
                  : <><Copy className="w-3 h-3" /><span>Copy</span></>
                }
              </button>
            </div>
          )}
        </div>

        {/* Timestamp */}
        {timestamp && (
          <span className="text-xs px-1" style={{ color: 'rgba(255,255,255,0.2)' }}>{timestamp}</span>
        )}

        {/* Sources */}
        {message.sources && message.sources.length > 0 && (
          <div className="flex flex-wrap gap-1.5 px-1">
            <span className="text-xs self-center" style={{ color: 'rgba(255,255,255,0.3)' }}>Sources:</span>
            {message.sources.map((source, i) => (
              <button
                key={i}
                onClick={() => onSourceClick && onSourceClick(source)}
                className="flex items-center gap-1 text-xs px-2.5 py-1 rounded-lg transition-all"
                style={{
                  background: 'rgba(99,102,241,0.15)',
                  border: '1px solid rgba(99,102,241,0.3)',
                  color: '#a5b4fc',
                }}
                onMouseEnter={e => {
                  e.currentTarget.style.background = 'rgba(99,102,241,0.25)'
                  e.currentTarget.style.boxShadow = '0 0 12px rgba(99,102,241,0.3)'
                }}
                onMouseLeave={e => {
                  e.currentTarget.style.background = 'rgba(99,102,241,0.15)'
                  e.currentTarget.style.boxShadow = 'none'
                }}
              >
                <FileText className="w-3 h-3" />
                <span>Doc {source.document_id.substring(0, 4)}…</span>
                <span style={{ color: 'rgba(165,180,252,0.4)' }}>·</span>
                <span>§{source.chunk_index}</span>
              </button>
            ))}
          </div>
        )}

        {/* Follow-up suggestions */}
        {message.follow_up_suggestions && message.follow_up_suggestions.length > 0 && (
          <div className="flex flex-wrap gap-2 px-1 pt-1">
            {message.follow_up_suggestions.map((s, i) => (
              <button
                key={i}
                data-suggestion={s}
                className="text-xs px-3 py-1.5 rounded-full transition-all duration-200"
                style={{
                  background: 'rgba(99,102,241,0.1)',
                  border: '1px solid rgba(99,102,241,0.25)',
                  color: '#a5b4fc',
                }}
                onMouseEnter={e => {
                  e.currentTarget.style.background = 'rgba(99,102,241,0.22)'
                  e.currentTarget.style.borderColor = 'rgba(99,102,241,0.45)'
                  e.currentTarget.style.boxShadow = '0 0 12px rgba(99,102,241,0.25)'
                }}
                onMouseLeave={e => {
                  e.currentTarget.style.background = 'rgba(99,102,241,0.1)'
                  e.currentTarget.style.borderColor = 'rgba(99,102,241,0.25)'
                  e.currentTarget.style.boxShadow = 'none'
                }}
              >
                ✦ {s}
              </button>
            ))}
          </div>
        )}
      </div>
    </motion.div>
  )
}

/* ─── Main component ────────────────────────────────────────────────────── */
export default function ChatInterface({ selectedDocuments, onDocumentSelect, onSourceClick }) {
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [conversationId, setConversationId] = useState(null)
  const [documents, setDocuments] = useState([])
  const [latestAssistantIndex, setLatestAssistantIndex] = useState(null)
  const abortControllerRef = useRef(null)
  const messagesEndRef = useRef(null)
  const textareaRef = useRef(null)

  useEffect(() => { loadDocuments() }, [])
  useEffect(() => { scrollToBottom() }, [messages])

  // Auto-resize textarea
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto'
      textareaRef.current.style.height = Math.min(textareaRef.current.scrollHeight, 160) + 'px'
    }
  }, [input])

  const loadDocuments = async () => {
    try {
      const data = await documentsAPI.getDocuments()
      setDocuments(data)
    } catch (err) {
      console.error('Error loading documents:', err)
    }
  }

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  const handleSubmit = async (e) => {
    e?.preventDefault()
    const text = input.trim()
    if (!text || loading) return

    setInput('')
    const userMsg = { role: 'user', content: text, timestamp: new Date().toISOString() }
    setMessages(prev => [...prev, userMsg])
    setLoading(true)

    const assistantMsg = {
      role: 'assistant',
      content: '',
      messageId: null,
      sources: [],
      follow_up_suggestions: [],
      timestamp: new Date().toISOString(),
    }

    let assistantIndex = -1
    setMessages(prev => {
      assistantIndex = prev.length
      const next = [...prev, assistantMsg]
      return next
    })
    setLatestAssistantIndex(assistantIndex)

    const updateAssistant = (patch) => {
      setMessages(prev => prev.map((m, i) => (i === assistantIndex ? { ...m, ...patch } : m)))
    }

    try {
      const controller = new AbortController()
      abortControllerRef.current = controller

      let streamedText = ''
      await chatAPI.streamMessage({
        message: text,
        conversationId,
        documentIds: selectedDocuments.length > 0 ? selectedDocuments : null,
        signal: controller.signal,
        onContent: (chunk) => {
          streamedText += chunk
          updateAssistant({ content: streamedText })
        },
        onSources: (sources) => {
          updateAssistant({ sources })
        },
        onFollowUps: (suggestions) => {
          updateAssistant({ follow_up_suggestions: suggestions })
        },
        onDone: (payload) => {
          if (payload?.conversation_id) {
            setConversationId(payload.conversation_id)
          }
          if (payload?.message_id) {
            updateAssistant({ messageId: payload.message_id })
          }
        },
      })

      if (!streamedText.trim()) {
        // Safety fallback when stream yields no content (proxy/network edge cases).
        const response = await chatAPI.sendMessage(
          text,
          conversationId,
          selectedDocuments.length > 0 ? selectedDocuments : null
        )
        setConversationId(response.conversation_id)
        updateAssistant({
          content: response.response,
          messageId: response.message_id,
          sources: response.sources,
          follow_up_suggestions: response.follow_up_suggestions,
        })
      }
    } catch (err) {
      if (err?.name === 'AbortError') {
        updateAssistant({
          content: 'Response generation stopped.',
          error: true,
        })
        return
      }

      console.error('Error:', err)
      updateAssistant({
        content: 'Sorry, I encountered an error. Please try again.',
        error: true,
      })
    } finally {
      abortControllerRef.current = null
      setLoading(false)
    }
  }

  const stopStreaming = () => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort()
    }
  }

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSubmit()
    }
  }

  const handleFeedback = async (messageId, feedbackType) => {
    try {
      await feedbackAPI.submitFeedback(messageId, feedbackType)
      setMessages(prev => prev.map(m =>
        m.messageId === messageId ? { ...m, feedback: feedbackType } : m
      ))
    } catch (err) {
      console.error('Feedback error:', err)
    }
  }

  const toggleDocument = (id) => {
    onDocumentSelect(
      selectedDocuments.includes(id)
        ? selectedDocuments.filter(d => d !== id)
        : [...selectedDocuments, id]
    )
  }

  const handleSuggestionClick = (text) => {
    setInput(text)
    textareaRef.current?.focus()
  }

  const clearChat = () => {
    setMessages([])
    setConversationId(null)
    setLatestAssistantIndex(null)
  }

  return (
    <div className="flex h-full gap-4">

      {/* ── Document sidebar ── */}
      <div className="w-56 flex-shrink-0 flex flex-col gap-3">
        <div
          className="flex-1 flex flex-col overflow-hidden rounded-2xl p-4"
          style={{
            background: 'rgba(255,255,255,0.03)',
            border: '1px solid rgba(255,255,255,0.07)',
            backdropFilter: 'blur(12px)',
          }}
        >
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-xs font-semibold uppercase tracking-wider" style={{ color: 'rgba(255,255,255,0.35)' }}>
              Documents
            </h3>
            {selectedDocuments.length > 0 && (
              <button
                onClick={() => onDocumentSelect([])}
                className="text-xs transition-colors"
                style={{ color: '#818cf8' }}
                onMouseEnter={e => e.currentTarget.style.color = '#a5b4fc'}
                onMouseLeave={e => e.currentTarget.style.color = '#818cf8'}
              >
                Clear
              </button>
            )}
          </div>

          {documents.length === 0 ? (
            <div className="flex-1 flex flex-col items-center justify-center text-center gap-2">
              <FileText className="w-8 h-8" style={{ color: 'rgba(255,255,255,0.1)' }} />
              <p className="text-xs" style={{ color: 'rgba(255,255,255,0.3)' }}>No documents yet</p>
            </div>
          ) : (
            <div className="space-y-1.5 overflow-y-auto flex-1 pr-0.5">
              {documents.map(doc => {
                const active = selectedDocuments.includes(doc.id)
                return (
                  <button
                    key={doc.id}
                    onClick={() => toggleDocument(doc.id)}
                    className="w-full flex items-center gap-2.5 p-2.5 rounded-xl text-left transition-all duration-200"
                    style={{
                      background: active ? 'rgba(99,102,241,0.15)' : 'rgba(255,255,255,0.03)',
                      border: active ? '1px solid rgba(99,102,241,0.35)' : '1px solid rgba(255,255,255,0.06)',
                      boxShadow: active ? '0 0 12px rgba(99,102,241,0.2)' : 'none',
                    }}
                  >
                    <div
                      className="flex-shrink-0 w-7 h-7 rounded-lg flex items-center justify-center"
                      style={{ background: active ? 'rgba(99,102,241,0.2)' : 'rgba(255,255,255,0.06)' }}
                    >
                      <FileText
                        className="w-3.5 h-3.5"
                        style={{ color: active ? '#818cf8' : 'rgba(255,255,255,0.35)' }}
                      />
                    </div>
                    <div className="flex-1 min-w-0">
                      <p className="text-xs font-medium truncate" style={{ color: active ? '#c7d2fe' : 'rgba(255,255,255,0.65)' }}>
                        {doc.filename}
                      </p>
                      <p className="text-xs" style={{ color: 'rgba(255,255,255,0.3)' }}>{doc.chunk_count} chunks</p>
                    </div>
                    {active && (
                      <div
                        className="w-1.5 h-1.5 rounded-full flex-shrink-0"
                        style={{ background: '#818cf8', boxShadow: '0 0 6px #818cf8' }}
                      />
                    )}
                  </button>
                )
              })}
            </div>
          )}

          {selectedDocuments.length > 0 && (
            <div
              className="mt-3 px-2.5 py-1.5 rounded-lg"
              style={{ background: 'rgba(99,102,241,0.12)', border: '1px solid rgba(99,102,241,0.2)' }}
            >
              <p className="text-xs font-medium" style={{ color: '#a5b4fc' }}>
                {selectedDocuments.length} doc{selectedDocuments.length > 1 ? 's' : ''} selected
              </p>
            </div>
          )}
        </div>

        {/* Clear chat button */}
        {messages.length > 0 && (
          <button
            onClick={clearChat}
            className="w-full flex items-center justify-center gap-1.5 py-2 rounded-xl text-xs transition-all duration-200"
            style={{
              background: 'rgba(255,255,255,0.03)',
              border: '1px solid rgba(255,255,255,0.07)',
              color: 'rgba(255,255,255,0.4)',
            }}
            onMouseEnter={e => {
              e.currentTarget.style.background = 'rgba(239,68,68,0.1)'
              e.currentTarget.style.borderColor = 'rgba(239,68,68,0.25)'
              e.currentTarget.style.color = '#f87171'
            }}
            onMouseLeave={e => {
              e.currentTarget.style.background = 'rgba(255,255,255,0.03)'
              e.currentTarget.style.borderColor = 'rgba(255,255,255,0.07)'
              e.currentTarget.style.color = 'rgba(255,255,255,0.4)'
            }}
          >
            <RotateCcw className="w-3.5 h-3.5" />
            New chat
          </button>
        )}
      </div>

      {/* ── Chat area ── */}
      <div
        className="flex-1 min-w-0 flex flex-col rounded-2xl overflow-hidden"
        style={{
          background: 'rgba(255,255,255,0.03)',
          border: '1px solid rgba(255,255,255,0.07)',
          backdropFilter: 'blur(12px)',
        }}
      >
        {/* Messages */}
        <div className="flex-1 overflow-y-auto p-5 space-y-5">
          {messages.length === 0 && (
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className="h-full flex flex-col items-center justify-center gap-6 py-10"
            >
              <div className="text-center">
                <div
                  className="w-16 h-16 mx-auto rounded-2xl flex items-center justify-center mb-4"
                  style={{
                    background: 'linear-gradient(135deg, #6366f1, #d946ef)',
                    boxShadow: '0 0 40px rgba(99,102,241,0.5)',
                  }}
                >
                  <MessageSquare className="w-8 h-8 text-white" />
                </div>
                <h2 className="text-lg font-semibold" style={{ color: 'rgba(255,255,255,0.9)' }}>
                  Ask your documents anything
                </h2>
                <p className="text-sm mt-1" style={{ color: 'rgba(255,255,255,0.35)' }}>
                  {documents.length === 0
                    ? 'Upload a document first, then ask questions about it.'
                    : 'Select documents from the sidebar and start chatting.'}
                </p>
              </div>

              <div className="grid grid-cols-2 gap-2.5 w-full max-w-lg">
                {STARTER_PROMPTS.map(({ icon: Icon, label, text, color }) => (
                  <motion.button
                    key={label}
                    whileHover={{ scale: 1.02, y: -2 }}
                    whileTap={{ scale: 0.98 }}
                    onClick={() => handleSuggestionClick(text)}
                    className="flex items-start gap-3 p-3.5 rounded-xl text-left transition-all duration-200"
                    style={{
                      background: 'rgba(255,255,255,0.04)',
                      border: '1px solid rgba(255,255,255,0.08)',
                    }}
                    onMouseEnter={e => {
                      e.currentTarget.style.background = `rgba(${color === '#6366f1' ? '99,102,241' : color === '#d946ef' ? '217,70,239' : color === '#22d3ee' ? '34,211,238' : '245,158,11'},0.1)`
                      e.currentTarget.style.borderColor = `${color}40`
                      e.currentTarget.style.boxShadow = `0 0 20px ${color}25`
                    }}
                    onMouseLeave={e => {
                      e.currentTarget.style.background = 'rgba(255,255,255,0.04)'
                      e.currentTarget.style.borderColor = 'rgba(255,255,255,0.08)'
                      e.currentTarget.style.boxShadow = 'none'
                    }}
                  >
                    <div
                      className="w-7 h-7 rounded-lg flex items-center justify-center flex-shrink-0 transition-all"
                      style={{ background: `${color}20`, border: `1px solid ${color}35` }}
                    >
                      <Icon className="w-3.5 h-3.5" style={{ color }} />
                    </div>
                    <div>
                      <p className="text-xs font-semibold mb-0.5" style={{ color: 'rgba(255,255,255,0.8)' }}>{label}</p>
                      <p className="text-xs line-clamp-2" style={{ color: 'rgba(255,255,255,0.4)' }}>{text}</p>
                    </div>
                  </motion.button>
                ))}
              </div>
            </motion.div>
          )}

          <AnimatePresence initial={false}>
            {messages.map((message, index) => (
              <Message
                key={index}
                message={message}
                onFeedback={handleFeedback}
                onSourceClick={onSourceClick}
                isLatestAssistant={index === latestAssistantIndex}
              />
            ))}

            {loading && (
              <motion.div
                key="loading"
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0 }}
                className="flex items-start gap-2.5"
              >
                <div
                  className="w-7 h-7 rounded-full flex items-center justify-center flex-shrink-0"
                  style={{
                    background: 'linear-gradient(135deg, #6366f1, #d946ef)',
                    boxShadow: '0 0 12px rgba(99,102,241,0.5)',
                  }}
                >
                  <Sparkles className="w-3.5 h-3.5 text-white" />
                </div>
                <div
                  className="rounded-2xl rounded-bl-sm px-5 py-4"
                  style={{
                    background: 'rgba(255,255,255,0.05)',
                    border: '1px solid rgba(255,255,255,0.08)',
                  }}
                >
                  <div className="flex items-center gap-1.5">
                    <div className="typing-dot w-2 h-2" />
                    <div className="typing-dot w-2 h-2" />
                    <div className="typing-dot w-2 h-2" />
                  </div>
                </div>
              </motion.div>
            )}
          </AnimatePresence>

          <div ref={messagesEndRef} />
        </div>

        {/* Input */}
        <div
          className="p-4"
          style={{ borderTop: '1px solid rgba(255,255,255,0.06)', background: 'rgba(0,0,0,0.2)' }}
        >
          <form onSubmit={handleSubmit}>
            <div
              className="flex gap-2 items-end rounded-2xl px-4 py-3 transition-all duration-200"
              style={{
                background: 'rgba(255,255,255,0.05)',
                border: '1px solid rgba(255,255,255,0.1)',
              }}
              onFocusCapture={e => {
                e.currentTarget.style.borderColor = 'rgba(99,102,241,0.5)'
                e.currentTarget.style.boxShadow = '0 0 0 3px rgba(99,102,241,0.12)'
              }}
              onBlurCapture={e => {
                e.currentTarget.style.borderColor = 'rgba(255,255,255,0.1)'
                e.currentTarget.style.boxShadow = 'none'
              }}
            >
              <VoiceInput
                onTranscript={(text) => setInput(prev => prev ? prev + ' ' + text : text)}
                disabled={loading}
              />
              <textarea
                ref={textareaRef}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Ask anything about your documents… (Enter to send)"
                rows={1}
                disabled={loading}
                className="flex-1 resize-none bg-transparent outline-none text-sm leading-relaxed py-0.5 max-h-40"
                style={{
                  color: 'rgba(255,255,255,0.9)',
                }}
              />
              <button
                type={loading ? 'button' : 'submit'}
                onClick={loading ? stopStreaming : undefined}
                disabled={!loading && !input.trim()}
                className="flex-shrink-0 w-9 h-9 rounded-xl flex items-center justify-center transition-all duration-200 active:scale-95 disabled:opacity-30 disabled:cursor-not-allowed"
                style={{
                  background: loading
                    ? 'rgba(239,68,68,0.8)'
                    : input.trim()
                      ? 'linear-gradient(135deg, #6366f1, #d946ef)'
                      : 'rgba(255,255,255,0.06)',
                  boxShadow: loading
                    ? '0 0 14px rgba(239,68,68,0.45)'
                    : input.trim() ? '0 0 16px rgba(99,102,241,0.5)' : 'none',
                  color: '#fff',
                }}
                title={loading ? 'Stop generation' : 'Send message'}
              >
                {loading ? <span className="text-xs font-bold">■</span> : <Send className="w-4 h-4" />}
              </button>
            </div>
            <p className="text-xs mt-1.5 pl-1" style={{ color: 'rgba(255,255,255,0.2)' }}>
              {input.length > 0 ? `${input.length} chars` : 'Enter ↵ to send · Shift+Enter for new line'}
            </p>
          </form>
        </div>
      </div>
    </div>
  )
}
