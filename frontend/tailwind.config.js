/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  darkMode: 'class',
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
      },
      colors: {
        primary: {
          50:  '#eef2ff',
          100: '#e0e7ff',
          200: '#c7d2fe',
          300: '#a5b4fc',
          400: '#818cf8',
          500: '#6366f1',
          600: '#4f46e5',
          700: '#4338ca',
          800: '#3730a3',
          900: '#312e81',
          950: '#1e1b4b',
        },
        accent: {
          50:  '#fdf4ff',
          100: '#fae8ff',
          200: '#f5d0fe',
          300: '#f0abfc',
          400: '#e879f9',
          500: '#d946ef',
          600: '#c026d3',
          700: '#a21caf',
          800: '#86198f',
          900: '#701a75',
          950: '#4a0764',
        },
        cyan: {
          50:  '#ecfeff',
          100: '#cffafe',
          200: '#a5f3fc',
          300: '#67e8f9',
          400: '#22d3ee',
          500: '#06b6d4',
          600: '#0891b2',
          700: '#0e7490',
          800: '#155e75',
          900: '#164e63',
        },
        surface: {
          50:  '#f8fafc',
          100: '#f1f5f9',
          200: '#e2e8f0',
          800: '#1e293b',
          900: '#0f172a',
          950: '#020617',
        },
        dark: {
          50:  '#1a1d2e',
          100: '#141624',
          200: '#0e1018',
          300: '#080b14',
          400: '#050710',
        }
      },
      backgroundImage: {
        'gradient-radial': 'radial-gradient(var(--tw-gradient-stops))',
        'mesh-gradient': 'radial-gradient(at 40% 20%, hsla(248,100%,75%,0.3) 0px, transparent 50%), radial-gradient(at 80% 0%, hsla(290,80%,70%,0.2) 0px, transparent 50%), radial-gradient(at 0% 50%, hsla(355,80%,70%,0.15) 0px, transparent 50%)',
        'glow-conic': 'conic-gradient(from 90deg at 40% 50%, #6366f1, #d946ef, #22d3ee, #6366f1)',
      },
      animation: {
        'float':        'float 6s ease-in-out infinite',
        'float-slow':   'float 9s ease-in-out infinite',
        'float-rev':    'float 7s ease-in-out infinite reverse',
        'glow-pulse':   'glowPulse 2.5s ease-in-out infinite',
        'shimmer':      'shimmer 2s linear infinite',
        'slide-up':     'slideUp 0.45s cubic-bezier(0.16,1,0.3,1)',
        'fade-in':      'fadeIn 0.35s ease-out',
        'bounce-dot':   'bounceDot 1.2s ease-in-out infinite',
        'scale-in':     'scaleIn 0.25s cubic-bezier(0.16,1,0.3,1)',
        'blob':         'blobMove 14s ease-in-out infinite',
        'blob-slow':    'blobMove 20s ease-in-out infinite reverse',
        'spin-slow':    'spinSlow 8s linear infinite',
        'border-pulse': 'borderPulse 2s ease-in-out infinite',
      },
      keyframes: {
        float: {
          '0%, 100%': { transform: 'translateY(0px) rotate(0deg)' },
          '33%':       { transform: 'translateY(-18px) rotate(1.5deg)' },
          '66%':       { transform: 'translateY(-10px) rotate(-1deg)' },
        },
        glowPulse: {
          '0%, 100%': { boxShadow: '0 0 20px rgba(99,102,241,0.3)' },
          '50%':       { boxShadow: '0 0 45px rgba(99,102,241,0.65), 0 0 80px rgba(217,70,239,0.2)' },
        },
        shimmer: {
          '0%':   { backgroundPosition: '-200% 0' },
          '100%': { backgroundPosition: '200% 0' },
        },
        slideUp: {
          from: { opacity: '0', transform: 'translateY(18px)' },
          to:   { opacity: '1', transform: 'translateY(0)' },
        },
        fadeIn: {
          from: { opacity: '0' },
          to:   { opacity: '1' },
        },
        bounceDot: {
          '0%, 60%, 100%': { transform: 'translateY(0) scale(1)', opacity: '0.7' },
          '30%':            { transform: 'translateY(-7px) scale(1.1)', opacity: '1' },
        },
        scaleIn: {
          from: { opacity: '0', transform: 'scale(0.88)' },
          to:   { opacity: '1', transform: 'scale(1)' },
        },
        blobMove: {
          '0%, 100%': { borderRadius: '60% 40% 30% 70% / 60% 30% 70% 40%' },
          '50%':       { borderRadius: '30% 60% 70% 40% / 50% 60% 30% 60%' },
        },
        spinSlow: {
          from: { transform: 'rotate(0deg)' },
          to:   { transform: 'rotate(360deg)' },
        },
        borderPulse: {
          '0%, 100%': { opacity: '0.5' },
          '50%':       { opacity: '1' },
        },
      },
      boxShadow: {
        'glow':      '0 0 20px rgba(99,102,241,0.25)',
        'glow-lg':   '0 0 40px rgba(99,102,241,0.4)',
        'glow-xl':   '0 0 60px rgba(99,102,241,0.5)',
        'glow-accent': '0 0 24px rgba(217,70,239,0.35)',
        'glow-cyan': '0 0 24px rgba(34,211,238,0.35)',
        'glass':     '0 8px 32px rgba(0,0,0,0.28), inset 0 1px 0 rgba(255,255,255,0.12)',
        'card':      '0 4px 24px rgba(0,0,0,0.07), 0 1px 4px rgba(0,0,0,0.04)',
        'card-hover':'0 12px 40px rgba(99,102,241,0.18), 0 4px 16px rgba(0,0,0,0.08)',
        'inner-glow':'inset 0 0 20px rgba(99,102,241,0.1)',
      },
      backdropBlur: {
        xs: '2px',
        '4xl': '72px',
      },
      borderRadius: {
        '3xl': '1.5rem',
        '4xl': '2rem',
      },
    },
  },
  plugins: [],
}
