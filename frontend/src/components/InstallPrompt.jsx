import { useState, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Download, X, RefreshCw, Wifi } from 'lucide-react'

/**
 * InstallPrompt — handles three PWA UI scenarios:
 *   1. Install banner  – shows when the browser fires `beforeinstallprompt`
 *   2. Update banner   – shows when the SW detects a new version (sw-update-available)
 *   3. Offline banner  – shows when the user loses network connectivity
 */
export default function InstallPrompt() {
  const [installPrompt, setInstallPrompt]     = useState(null)
  const [showInstall, setShowInstall]         = useState(false)
  const [showUpdate, setShowUpdate]           = useState(false)
  const [isOffline, setIsOffline]             = useState(!navigator.onLine)

  // ── PWA install prompt ──────────────────────────────────────────────────
  useEffect(() => {
    const handleBeforeInstall = (e) => {
      e.preventDefault()
      setInstallPrompt(e)
      setShowInstall(true)
    }
    window.addEventListener('beforeinstallprompt', handleBeforeInstall)
    return () => window.removeEventListener('beforeinstallprompt', handleBeforeInstall)
  }, [])

  // ── SW update notification ──────────────────────────────────────────────
  useEffect(() => {
    const handleUpdate = () => setShowUpdate(true)
    window.addEventListener('sw-update-available', handleUpdate)
    return () => window.removeEventListener('sw-update-available', handleUpdate)
  }, [])

  // ── Offline / online detection ──────────────────────────────────────────
  useEffect(() => {
    const goOffline = () => setIsOffline(true)
    const goOnline  = () => setIsOffline(false)
    window.addEventListener('offline', goOffline)
    window.addEventListener('online',  goOnline)
    return () => {
      window.removeEventListener('offline', goOffline)
      window.removeEventListener('online',  goOnline)
    }
  }, [])

  const handleInstall = async () => {
    if (!installPrompt) return
    await installPrompt.prompt()
    setShowInstall(false)
    setInstallPrompt(null)
  }

  const handleUpdate = () => {
    window.location.reload()
  }

  return (
    <>
      {/* ── Install Banner ── */}
      <AnimatePresence>
        {showInstall && (
          <Banner
            icon={<Download className="w-5 h-5 text-indigo-400" />}
            title="Install DocuChat"
            description="Add to your home screen for offline access and a faster experience."
            actionLabel="Install"
            onAction={handleInstall}
            onDismiss={() => setShowInstall(false)}
            colorClass="border-indigo-500/30 bg-indigo-950/80"
          />
        )}
      </AnimatePresence>

      {/* ── Update Banner ── */}
      <AnimatePresence>
        {showUpdate && (
          <Banner
            icon={<RefreshCw className="w-5 h-5 text-emerald-400" />}
            title="Update Available"
            description="A new version of DocuChat is ready. Reload to get the latest features."
            actionLabel="Reload"
            onAction={handleUpdate}
            onDismiss={() => setShowUpdate(false)}
            colorClass="border-emerald-500/30 bg-emerald-950/80"
          />
        )}
      </AnimatePresence>

      {/* ── Offline Banner ── */}
      <AnimatePresence>
        {isOffline && (
          <motion.div
            initial={{ y: -60, opacity: 0 }}
            animate={{ y: 0, opacity: 1 }}
            exit={{ y: -60, opacity: 0 }}
            className="fixed top-4 left-1/2 -translate-x-1/2 z-50
                       flex items-center gap-3 px-5 py-3 rounded-xl border
                       border-amber-500/30 bg-amber-950/80 backdrop-blur-xl
                       shadow-2xl text-amber-100 text-sm font-medium"
          >
            <Wifi className="w-4 h-4 text-amber-400 shrink-0" />
            <span>You're offline — some features may be limited.</span>
          </motion.div>
        )}
      </AnimatePresence>
    </>
  )
}

// ── Reusable banner sub-component ───────────────────────────────────────────
function Banner({ icon, title, description, actionLabel, onAction, onDismiss, colorClass }) {
  return (
    <motion.div
      initial={{ y: -80, opacity: 0 }}
      animate={{ y: 0, opacity: 1 }}
      exit={{ y: -80, opacity: 0 }}
      transition={{ type: 'spring', damping: 20 }}
      className={`fixed top-4 left-1/2 -translate-x-1/2 z-50 w-[90vw] max-w-md
                  flex items-start gap-4 px-5 py-4 rounded-2xl border
                  backdrop-blur-xl shadow-2xl ${colorClass}`}
    >
      <div className="mt-0.5 shrink-0">{icon}</div>
      <div className="flex-1 min-w-0">
        <p className="text-white font-semibold text-sm">{title}</p>
        <p className="text-white/60 text-xs mt-0.5 leading-relaxed">{description}</p>
        <button
          onClick={onAction}
          className="mt-3 px-4 py-1.5 rounded-lg bg-white/10 hover:bg-white/20
                     text-white text-xs font-medium transition-colors"
        >
          {actionLabel}
        </button>
      </div>
      <button
        onClick={onDismiss}
        className="shrink-0 p-1 rounded-lg text-white/40 hover:text-white/70
                   hover:bg-white/10 transition-colors"
        aria-label="Dismiss"
      >
        <X className="w-4 h-4" />
      </button>
    </motion.div>
  )
}
