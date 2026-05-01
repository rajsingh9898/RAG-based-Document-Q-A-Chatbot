import { Link, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { MessageSquare, FileText, LogOut, BarChart2, Sparkles } from 'lucide-react'
import { motion } from 'framer-motion'

const navLinks = [
  { to: '/chat',      icon: MessageSquare, label: 'Chat'      },
  { to: '/documents', icon: FileText,      label: 'Documents' },
  { to: '/dashboard', icon: BarChart2,     label: 'Dashboard' },
]

export default function Navbar() {
  const { user, signOut } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()

  const handleSignOut = async () => {
    await signOut()
    navigate('/login')
  }

  const initials = user?.email
    ? user.email.slice(0, 2).toUpperCase()
    : '?'

  return (
    <nav
      className="sticky top-0 z-50"
      style={{
        background: 'rgba(8, 11, 20, 0.75)',
        backdropFilter: 'blur(24px) saturate(1.4)',
        WebkitBackdropFilter: 'blur(24px) saturate(1.4)',
        borderBottom: '1px solid rgba(255,255,255,0.07)',
        boxShadow: '0 4px 24px rgba(0,0,0,0.3)',
      }}
    >
      <div className="container mx-auto px-4" style={{ maxWidth: 1200 }}>
        <div className="flex items-center justify-between h-16">

          {/* Logo */}
          <div className="flex items-center gap-8">
            <Link to="/chat" className="flex items-center gap-2.5 group">
              <div
                className="w-9 h-9 rounded-xl flex items-center justify-center transition-all duration-300 group-hover:scale-105"
                style={{
                  background: 'linear-gradient(135deg, #6366f1, #d946ef)',
                  boxShadow: '0 0 20px rgba(99,102,241,0.5)',
                }}
              >
                <Sparkles className="w-5 h-5 text-white" />
              </div>
              <span
                className="text-lg font-bold hidden sm:block"
                style={{
                  background: 'linear-gradient(135deg, #a5b4fc, #e879f9, #67e8f9)',
                  WebkitBackgroundClip: 'text',
                  WebkitTextFillColor: 'transparent',
                }}
              >
                DocMind AI
              </span>
            </Link>

            {/* Nav links */}
            <div className="hidden md:flex items-center gap-1">
              {navLinks.map(({ to, icon: Icon, label }) => {
                const isActive = location.pathname === to
                return (
                  <Link
                    key={to}
                    to={to}
                    className={`nav-link ${isActive ? 'nav-link-active' : 'nav-link-inactive'}`}
                  >
                    <Icon className="w-4 h-4" />
                    <span>{label}</span>
                    {isActive && (
                      <motion.div
                        layoutId="nav-indicator"
                        className="absolute inset-0 rounded-lg -z-10"
                        style={{ background: 'rgba(99,102,241,0.15)' }}
                        transition={{ type: 'spring', stiffness: 400, damping: 30 }}
                      />
                    )}
                  </Link>
                )
              })}
            </div>
          </div>

          {/* Right side */}
          <div className="flex items-center gap-3">
            {user && (
              <>
                {/* Avatar + user info */}
                <div className="hidden sm:flex items-center gap-2.5">
                  <div
                    className="w-8 h-8 rounded-full flex items-center justify-center text-white text-xs font-bold"
                    style={{
                      background: 'linear-gradient(135deg, #818cf8, #d946ef)',
                      boxShadow: '0 0 12px rgba(99,102,241,0.4)',
                    }}
                  >
                    {initials}
                  </div>
                  <div className="hidden lg:block">
                    <p className="text-xs font-medium leading-none" style={{ color: 'rgba(255,255,255,0.85)' }}>
                      {user.displayName || 'User'}
                    </p>
                    <p className="text-xs mt-0.5 truncate max-w-[140px]" style={{ color: 'rgba(255,255,255,0.4)' }}>
                      {user.email}
                    </p>
                  </div>
                </div>

                <div className="w-px h-6 hidden sm:block" style={{ background: 'rgba(255,255,255,0.1)' }} />

                {/* Sign out */}
                <button
                  onClick={handleSignOut}
                  className="flex items-center gap-1.5 text-sm py-1.5 px-2.5 rounded-lg transition-all duration-200"
                  style={{ color: 'rgba(255,255,255,0.45)' }}
                  onMouseEnter={e => {
                    e.currentTarget.style.color = '#f87171'
                    e.currentTarget.style.background = 'rgba(239,68,68,0.1)'
                  }}
                  onMouseLeave={e => {
                    e.currentTarget.style.color = 'rgba(255,255,255,0.45)'
                    e.currentTarget.style.background = 'transparent'
                  }}
                  title="Sign out"
                >
                  <LogOut className="w-4 h-4" />
                  <span className="hidden sm:inline font-medium">Sign out</span>
                </button>
              </>
            )}
          </div>
        </div>

        {/* Mobile nav */}
        <div className="md:hidden flex gap-1 pb-2 overflow-x-auto scrollbar-hide">
          {navLinks.map(({ to, icon: Icon, label }) => {
            const isActive = location.pathname === to
            return (
              <Link
                key={to}
                to={to}
                className={`nav-link flex-shrink-0 text-xs ${isActive ? 'nav-link-active' : 'nav-link-inactive'}`}
              >
                <Icon className="w-3.5 h-3.5" />
                <span>{label}</span>
              </Link>
            )
          })}
        </div>
      </div>
    </nav>
  )
}
