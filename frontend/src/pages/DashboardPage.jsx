import { useRef, useEffect } from 'react'
import { useQuery } from '@tanstack/react-query'
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer,
  CartesianGrid
} from 'recharts'
import Navbar from '../components/Navbar'
import { useAuth } from '../context/AuthContext'
import { motion } from 'framer-motion'
import {
  MessageSquare, FileText, Zap, TrendingUp,
  BarChart2, Clock, Activity
} from 'lucide-react'

const fetchUsage = async (userId) => {
  const response = await fetch('http://localhost:8000/api/analytics/usage', {
    headers: { Authorization: `Bearer ${userId}` },
  })
  if (!response.ok) throw new Error('Failed to fetch')
  return response.json()
}

/* ─── Animated count-up number ─────────────────────────────────────────── */
function CountUp({ target, duration = 1200, suffix = '' }) {
  const nodeRef = useRef(null)
  useEffect(() => {
    if (!target || !nodeRef.current) return
    let start = 0
    const step = target / (duration / 16)
    const timer = setInterval(() => {
      start = Math.min(start + step, target)
      if (nodeRef.current) {
        nodeRef.current.textContent = Math.round(start).toLocaleString() + suffix
      }
      if (start >= target) clearInterval(timer)
    }, 16)
    return () => clearInterval(timer)
  }, [target, duration, suffix])

  return <span ref={nodeRef}>0</span>
}

/* ─── Stat card ─────────────────────────────────────────────────────────── */
function StatCard({ icon: Icon, label, value, suffix = '', gradient, glowColor, delay = 0 }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 16, scale: 0.96 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      transition={{ delay, duration: 0.4, ease: [0.16, 1, 0.3, 1] }}
      className="stat-card"
      style={{
        background: gradient,
        boxShadow: `0 8px 32px ${glowColor}, 0 2px 8px rgba(0,0,0,0.4)`,
      }}
    >
      {/* Background decoration circles */}
      <div
        className="absolute -right-4 -top-4 w-28 h-28 rounded-full"
        style={{ background: 'rgba(255,255,255,0.08)' }}
      />
      <div
        className="absolute right-6 -bottom-8 w-20 h-20 rounded-full"
        style={{ background: 'rgba(255,255,255,0.05)' }}
      />

      <div className="relative z-10">
        <div className="flex items-center justify-between mb-4">
          <div
            className="w-10 h-10 rounded-xl flex items-center justify-center"
            style={{ background: 'rgba(255,255,255,0.2)' }}
          >
            <Icon className="w-5 h-5 text-white" />
          </div>
          <TrendingUp className="w-4 h-4" style={{ color: 'rgba(255,255,255,0.4)' }} />
        </div>
        <p className="text-xs font-semibold uppercase tracking-wider mb-1" style={{ color: 'rgba(255,255,255,0.6)' }}>
          {label}
        </p>
        <p className="text-3xl font-bold text-white">
          {value != null ? <CountUp target={Number(value) || 0} suffix={suffix} /> : '—'}
        </p>
      </div>
    </motion.div>
  )
}

/* ─── Skeleton ──────────────────────────────────────────────────────────── */
function DashboardSkeleton() {
  return (
    <div className="min-h-screen bg-page">
      <div className="h-16" style={{ background: 'rgba(8,11,20,0.75)', borderBottom: '1px solid rgba(255,255,255,0.07)' }} />
      <div className="container mx-auto px-4 py-8 max-w-5xl">
        <div className="skeleton h-12 w-56 rounded-2xl mb-8" />
        <div className="grid grid-cols-1 md:grid-cols-3 gap-5 mb-8">
          {[...Array(3)].map((_, i) => <div key={i} className="skeleton h-36 rounded-2xl" />)}
        </div>
        <div className="skeleton h-80 rounded-2xl mb-6" />
        <div className="skeleton h-40 rounded-2xl" />
      </div>
    </div>
  )
}

/* ─── Custom Tooltip ────────────────────────────────────────────────────── */
function CustomTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null
  return (
    <div
      className="rounded-xl px-4 py-3 text-sm"
      style={{
        background: 'rgba(12,15,28,0.95)',
        border: '1px solid rgba(99,102,241,0.3)',
        boxShadow: '0 8px 24px rgba(0,0,0,0.5)',
        backdropFilter: 'blur(12px)',
      }}
    >
      <p className="font-semibold mb-1" style={{ color: 'rgba(255,255,255,0.8)' }}>{label}</p>
      {payload.map((p, i) => (
        <p key={i} style={{ color: 'rgba(255,255,255,0.6)' }}>
          <span className="font-medium" style={{ color: p.fill }}>{p.name}</span>: {Number(p.value).toLocaleString()}
        </p>
      ))}
    </div>
  )
}

export default function DashboardPage() {
  const { user } = useAuth()

  const { data: usage, isLoading, isError } = useQuery({
    queryKey: ['usage', user?.uid],
    queryFn: () => fetchUsage(user?.uid),
    enabled: !!user?.uid,
    retry: 1,
  })

  if (isLoading) return <DashboardSkeleton />

  const chartData = [
    { name: 'Queries',  Queries:  usage?.total_queries   || 0 },
    { name: 'Docs',     Docs:     usage?.total_documents  || 0 },
    { name: 'Tokens',   Tokens:   Math.round((usage?.total_tokens_used || 0) / 100) },
  ]

  return (
    <div className="min-h-screen bg-page">
      <Navbar />

      <div className="container mx-auto px-4 py-8 max-w-5xl">

        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: -8 }}
          animate={{ opacity: 1, y: 0 }}
          className="flex items-center gap-3 mb-8"
        >
          <div
            className="w-11 h-11 rounded-xl flex items-center justify-center"
            style={{
              background: 'linear-gradient(135deg, #6366f1, #d946ef)',
              boxShadow: '0 0 24px rgba(99,102,241,0.5)',
            }}
          >
            <BarChart2 className="w-5 h-5 text-white" />
          </div>
          <div>
            <h1 className="text-2xl font-bold" style={{ color: 'rgba(255,255,255,0.95)' }}>Analytics Dashboard</h1>
            <p className="text-sm" style={{ color: 'rgba(255,255,255,0.35)' }}>Your usage overview</p>
          </div>
        </motion.div>

        {/* Error state */}
        {isError && (
          <div
            className="mb-6 p-4 rounded-xl text-sm flex items-center gap-2"
            style={{
              background: 'rgba(245,158,11,0.1)',
              border: '1px solid rgba(245,158,11,0.25)',
              color: '#fbbf24',
            }}
          >
            <Activity className="w-4 h-4 flex-shrink-0" />
            Could not load live analytics — showing demo data.
          </div>
        )}

        {/* Stat cards */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5 mb-8">
          <StatCard
            icon={MessageSquare}
            label="Total Queries"
            value={usage?.total_queries}
            gradient="linear-gradient(135deg, #4f46e5, #7c3aed)"
            glowColor="rgba(99,102,241,0.35)"
            delay={0}
          />
          <StatCard
            icon={FileText}
            label="Documents"
            value={usage?.total_documents}
            gradient="linear-gradient(135deg, #c026d3, #7c3aed)"
            glowColor="rgba(217,70,239,0.3)"
            delay={0.08}
          />
          <StatCard
            icon={Zap}
            label="Tokens Used"
            value={usage?.total_tokens_used}
            gradient="linear-gradient(135deg, #0891b2, #06b6d4)"
            glowColor="rgba(34,211,238,0.3)"
            delay={0.16}
          />
        </div>

        {/* Chart card */}
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.25 }}
          className="card mb-6"
        >
          <div className="flex items-center justify-between mb-6">
            <div>
              <h2 className="text-base font-semibold" style={{ color: 'rgba(255,255,255,0.9)' }}>Volume Overview</h2>
              <p className="text-xs mt-0.5" style={{ color: 'rgba(255,255,255,0.35)' }}>Tokens shown as ×100 for scale</p>
            </div>
            <div className="flex items-center gap-1.5 text-xs" style={{ color: 'rgba(255,255,255,0.3)' }}>
              <Clock className="w-3.5 h-3.5" />
              All time
            </div>
          </div>

          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={chartData} barCategoryGap="35%" barGap={4}>
              <defs>
                <linearGradient id="grad0" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#818cf8" stopOpacity={1} />
                  <stop offset="100%" stopColor="#4338ca" stopOpacity={0.7} />
                </linearGradient>
                <linearGradient id="grad1" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#e879f9" stopOpacity={1} />
                  <stop offset="100%" stopColor="#a21caf" stopOpacity={0.7} />
                </linearGradient>
                <linearGradient id="grad2" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#22d3ee" stopOpacity={1} />
                  <stop offset="100%" stopColor="#0284c7" stopOpacity={0.7} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" vertical={false} />
              <XAxis
                dataKey="name"
                tick={{ fontSize: 12, fill: 'rgba(255,255,255,0.4)' }}
                axisLine={false}
                tickLine={false}
              />
              <YAxis
                tick={{ fontSize: 11, fill: 'rgba(255,255,255,0.35)' }}
                axisLine={false}
                tickLine={false}
                width={32}
              />
              <Tooltip
                content={<CustomTooltip />}
                cursor={{ fill: 'rgba(99,102,241,0.06)', radius: 8 }}
              />
              <Bar dataKey="Queries" fill="url(#grad0)" radius={[8, 8, 0, 0]} maxBarSize={60} />
              <Bar dataKey="Docs"    fill="url(#grad1)" radius={[8, 8, 0, 0]} maxBarSize={60} />
              <Bar dataKey="Tokens"  fill="url(#grad2)" radius={[8, 8, 0, 0]} maxBarSize={60} />
            </BarChart>
          </ResponsiveContainer>
        </motion.div>

        {/* Quick summary */}
        <motion.div
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.35 }}
          className="card"
          style={{
            background: 'linear-gradient(135deg, rgba(99,102,241,0.08), rgba(217,70,239,0.05))',
            border: '1px solid rgba(99,102,241,0.2)',
          }}
        >
          <div className="flex items-center gap-2 mb-3">
            <Activity className="w-4 h-4" style={{ color: '#818cf8' }} />
            <h3 className="text-sm font-semibold" style={{ color: 'rgba(255,255,255,0.85)' }}>Session Summary</h3>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-center">
            {[
              { label: 'Avg chunks/query', value: usage?.total_queries > 0 ? (usage.total_tokens_used / usage.total_queries / 500).toFixed(1) : '—' },
              { label: 'Tokens / query',   value: usage?.total_queries > 0 ? Math.round(usage.total_tokens_used / usage.total_queries) : '—' },
              { label: 'Docs indexed',     value: usage?.total_documents ?? '—' },
              { label: 'Total queries',    value: usage?.total_queries ?? '—' },
            ].map(({ label, value }) => (
              <div
                key={label}
                className="rounded-xl py-3 px-2 transition-all duration-200"
                style={{ background: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.06)' }}
                onMouseEnter={e => {
                  e.currentTarget.style.background = 'rgba(99,102,241,0.12)'
                  e.currentTarget.style.borderColor = 'rgba(99,102,241,0.25)'
                }}
                onMouseLeave={e => {
                  e.currentTarget.style.background = 'rgba(255,255,255,0.04)'
                  e.currentTarget.style.borderColor = 'rgba(255,255,255,0.06)'
                }}
              >
                <p className="text-xs mb-1" style={{ color: 'rgba(255,255,255,0.35)' }}>{label}</p>
                <p className="text-lg font-bold" style={{ color: 'rgba(255,255,255,0.9)' }}>{value}</p>
              </div>
            ))}
          </div>
        </motion.div>
      </div>
    </div>
  )
}
