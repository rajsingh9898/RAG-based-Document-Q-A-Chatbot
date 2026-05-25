/**
 * EvalBadge — displays RAG quality scores inline in the chat interface.
 *
 * Shows an overall quality score ring + three sub-metric pills:
 *   • Context Relevance  — were retrieved chunks relevant?
 *   • Faithfulness       — is the answer grounded (no hallucinations)?
 *   • Answer Relevance   — does the answer address the question?
 *
 * Props:
 *   scores: {
 *     overall_score: number,          // 0–1
 *     context_relevance: number,
 *     faithfulness: number,
 *     answer_relevance: number,
 *   }
 *   isLoading?: boolean
 */

import { motion } from 'framer-motion'
import { ShieldCheck, Brain, Target, Layers } from 'lucide-react'

const METRICS = [
  { key: 'context_relevance', label: 'Context',     icon: Layers,      color: '#818cf8' },
  { key: 'faithfulness',      label: 'Grounded',    icon: ShieldCheck, color: '#34d399' },
  { key: 'answer_relevance',  label: 'On-Topic',    icon: Target,      color: '#f472b6' },
]

function scoreToColor(score) {
  if (score >= 0.8) return '#34d399'  // green
  if (score >= 0.6) return '#fbbf24'  // amber
  return '#f87171'                    // red
}

function scoreToLabel(score) {
  if (score >= 0.8) return 'Excellent'
  if (score >= 0.6) return 'Good'
  if (score >= 0.4) return 'Fair'
  return 'Poor'
}

export default function EvalBadge({ scores, isLoading = false }) {
  if (isLoading) {
    return (
      <div className="flex items-center gap-2 mt-2 opacity-50">
        <div className="w-3 h-3 rounded-full bg-indigo-400 animate-pulse" />
        <span className="text-xs text-white/40">Evaluating quality…</span>
      </div>
    )
  }

  if (!scores) return null

  const overall = scores.overall_score ?? 0
  const pct = Math.round(overall * 100)
  const color = scoreToColor(overall)
  const label = scoreToLabel(overall)

  // SVG ring parameters
  const r = 14
  const circ = 2 * Math.PI * r
  const dashOffset = circ - (circ * overall)

  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.3 }}
      className="flex flex-wrap items-center gap-3 mt-2 pt-2"
      style={{ borderTop: '1px solid rgba(255,255,255,0.06)' }}
    >
      {/* Overall score ring */}
      <div className="flex items-center gap-2 shrink-0">
        <div className="relative w-8 h-8">
          <svg viewBox="0 0 36 36" className="w-8 h-8 -rotate-90">
            <circle cx="18" cy="18" r={r} fill="none" stroke="rgba(255,255,255,0.08)" strokeWidth="3" />
            <motion.circle
              cx="18" cy="18" r={r}
              fill="none"
              stroke={color}
              strokeWidth="3"
              strokeLinecap="round"
              strokeDasharray={circ}
              initial={{ strokeDashoffset: circ }}
              animate={{ strokeDashoffset: dashOffset }}
              transition={{ duration: 1, ease: 'easeOut' }}
            />
          </svg>
          <span
            className="absolute inset-0 flex items-center justify-center text-[9px] font-bold"
            style={{ color }}
          >
            {pct}
          </span>
        </div>
        <div>
          <p className="text-[10px] font-semibold leading-none" style={{ color }}>
            {label}
          </p>
          <p className="text-[9px] leading-none mt-0.5" style={{ color: 'rgba(255,255,255,0.3)' }}>
            RAG Quality
          </p>
        </div>
      </div>

      {/* Sub-metric pills */}
      <div className="flex flex-wrap gap-1.5">
        {METRICS.map(({ key, label: metricLabel, icon: Icon, color: iconColor }) => {
          const val = scores[key] ?? 0
          const pctVal = Math.round(val * 100)
          const metricColor = scoreToColor(val)
          return (
            <div
              key={key}
              title={`${metricLabel}: ${pctVal}%`}
              className="flex items-center gap-1 px-2 py-0.5 rounded-full"
              style={{
                background: 'rgba(255,255,255,0.05)',
                border: '1px solid rgba(255,255,255,0.08)',
              }}
            >
              <Icon className="w-2.5 h-2.5" style={{ color: iconColor }} />
              <span className="text-[9px] font-medium" style={{ color: 'rgba(255,255,255,0.5)' }}>
                {metricLabel}
              </span>
              <span className="text-[9px] font-bold" style={{ color: metricColor }}>
                {pctVal}%
              </span>
            </div>
          )
        })}
      </div>
    </motion.div>
  )
}
