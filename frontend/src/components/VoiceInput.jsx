import { useState, useEffect, useRef } from 'react'
import { Mic, MicOff, Volume2, VolumeX } from 'lucide-react'
import { motion, AnimatePresence } from 'framer-motion'

export default function VoiceInput({ onTranscript, onSpeak, disabled = false }) {
  const [isListening, setIsListening] = useState(false)
  const [isSpeaking, setIsSpeaking]   = useState(false)
  const [transcript, setTranscript]   = useState('')
  const recognitionRef = useRef(null)

  useEffect(() => {
    if (!('webkitSpeechRecognition' in window || 'SpeechRecognition' in window)) return

    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition
    recognitionRef.current = new SpeechRecognition()
    recognitionRef.current.continuous     = false
    recognitionRef.current.interimResults = true
    recognitionRef.current.lang           = 'en-US'

    recognitionRef.current.onresult = (event) => {
      let interim = ''
      let final   = ''
      for (let i = event.resultIndex; i < event.results.length; i++) {
        const t = event.results[i][0].transcript
        if (event.results[i].isFinal) final   += t
        else                           interim += t
      }
      setTranscript(final || interim)
      if (final && onTranscript) onTranscript(final)
    }

    recognitionRef.current.onerror = () => setIsListening(false)
    recognitionRef.current.onend   = () => setIsListening(false)

    return () => recognitionRef.current?.stop()
  }, [onTranscript])

  const toggleListening = () => {
    if (!recognitionRef.current) return
    if (isListening) {
      recognitionRef.current.stop()
      setIsListening(false)
    } else {
      setTranscript('')
      recognitionRef.current.start()
      setIsListening(true)
    }
  }

  const speak = () => {
    if (!('speechSynthesis' in window) || !transcript) return
    window.speechSynthesis.cancel()
    const u = new SpeechSynthesisUtterance(transcript)
    u.onstart = () => setIsSpeaking(true)
    u.onend   = () => setIsSpeaking(false)
    window.speechSynthesis.speak(u)
    onSpeak?.(transcript)
  }

  const stopSpeaking = () => {
    window.speechSynthesis?.cancel()
    setIsSpeaking(false)
  }

  return (
    <div className="flex items-center gap-1.5 flex-shrink-0">
      {/* Mic button */}
      <div className="relative">
        <button
          type="button"
          onClick={toggleListening}
          disabled={disabled}
          title={isListening ? 'Stop listening' : 'Voice input'}
          className={`relative w-8 h-8 rounded-lg flex items-center justify-center transition-all duration-200 ${
            isListening
              ? 'bg-red-500 text-white shadow-sm hover:bg-red-600'
              : 'text-gray-400 hover:text-primary-600 hover:bg-primary-50'
          } ${disabled ? 'opacity-40 cursor-not-allowed' : ''}`}
        >
          {isListening ? <MicOff className="w-4 h-4" /> : <Mic className="w-4 h-4" />}
        </button>

        {/* Listening pulse ring */}
        <AnimatePresence>
          {isListening && (
            <motion.span
              initial={{ scale: 1, opacity: 0.6 }}
              animate={{ scale: 2, opacity: 0 }}
              exit={{ opacity: 0 }}
              transition={{ duration: 1, repeat: Infinity }}
              className="absolute inset-0 rounded-lg bg-red-400 pointer-events-none"
            />
          )}
        </AnimatePresence>
      </div>

      {/* Speaker button */}
      <button
        type="button"
        onClick={isSpeaking ? stopSpeaking : speak}
        disabled={!transcript || disabled}
        title={isSpeaking ? 'Stop speaking' : 'Read transcript aloud'}
        className={`w-8 h-8 rounded-lg flex items-center justify-center transition-all duration-200 ${
          isSpeaking
            ? 'bg-amber-400 text-white hover:bg-amber-500'
            : 'text-gray-400 hover:text-amber-500 hover:bg-amber-50'
        } ${(!transcript || disabled) ? 'opacity-40 cursor-not-allowed' : ''}`}
      >
        {isSpeaking ? <VolumeX className="w-4 h-4" /> : <Volume2 className="w-4 h-4" />}
      </button>
    </div>
  )
}
