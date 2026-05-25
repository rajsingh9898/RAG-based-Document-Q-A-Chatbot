# DocMind AI — RAG-based Document Q&A Chatbot

> **Enterprise-grade RAG chatbot** — Upload PDFs, Word files, and images, then ask questions and get AI-powered answers grounded in your documents.

[![CI](https://github.com/your-org/rag-chatbot/actions/workflows/ci.yml/badge.svg)](https://github.com/your-org/rag-chatbot/actions/workflows/ci.yml)
[![Security](https://github.com/your-org/rag-chatbot/actions/workflows/security.yml/badge.svg)](https://github.com/your-org/rag-chatbot/actions/workflows/security.yml)

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                     Browser / PWA Client                        │
│  React 18 + Vite  │  Framer Motion  │  TanStack Query          │
└────────────────────────────┬────────────────────────────────────┘
                             │ HTTPS / REST
┌────────────────────────────▼────────────────────────────────────┐
│                   FastAPI Backend (Python 3.11)                  │
│                                                                  │
│  Middleware Stack (outermost → innermost):                       │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │ TraceLogging → CORS/Security → DLP/PII → Auth → SlowAPI │    │
│  └─────────────────────────────────────────────────────────┘    │
│                                                                  │
│  ┌──────────────┐   ┌──────────────┐   ┌───────────────────┐   │
│  │ Agent Service│   │  Multimodal  │   │ Evaluation Service│   │
│  │  (CRAG Loop) │   │  (Vision RAG)│   │  (LLM Judge)      │   │
│  └──────┬───────┘   └──────┬───────┘   └───────────────────┘   │
│         │                  │                                     │
│  ┌──────▼───────┐   ┌──────▼───────┐                           │
│  │ Hybrid Search│   │ GPT-4o Vision│                           │
│  │ (BM25+Dense) │   │ (Charts/Imgs)│                           │
│  └──────┬───────┘   └──────────────┘                           │
└─────────┼───────────────────────────────────────────────────────┘
          │
    ┌─────▼─────┐   ┌─────────────┐   ┌──────────────┐
    │ Pinecone  │   │   Redis     │   │  Firebase    │
    │ Vector DB │   │  Cache/RL   │   │  Auth/DB     │
    └───────────┘   └─────────────┘   └──────────────┘
```

## Feature Highlights

### 🤖 Advanced AI — Corrective RAG (CRAG)
- **Agentic workflow** with 4 nodes: Route → Retrieve → Grade Documents → Generate + Grade Output
- **Self-correcting**: if the generated answer is hallucinated, it re-generates automatically
- **Vision RAG**: GPT-4o analyses charts and diagrams in PDFs, making them searchable
- **Hybrid search**: Dense (Pinecone) + Sparse (BM25) with score fusion
- **Automated evaluation**: LLM judge scores every response for Context Relevance, Faithfulness, and Answer Relevance

### 🔐 Security — Defence in Depth
| Layer | What it does |
|---|---|
| **DLP Middleware** | Redacts 8 PII types (emails, cards, SSN, AWS keys…) before they reach any LLM |
| **Input Sanitizer** | HTML stripping, Unicode normalization, null-byte removal, path-traversal defense |
| **Magic Bytes** | Validates files by binary signature, not just extension (blocks EXE-as-PDF) |
| **Prompt Guard** | Blocks 11 prompt-injection / jailbreak patterns |
| **Rate Limiting** | Per-user limits via SlowAPI + Redis |
| **Security Headers** | X-Frame-Options, HSTS, CSP, X-Content-Type-Options |
| **CORS** | Strict origin allowlist |

### 🚀 DevOps & Infrastructure
- **Docker**: Multi-stage Dockerfiles for backend (non-root user) and frontend (Nginx)
- **docker-compose**: One command spins up API + Frontend + Redis + Prometheus + Grafana
- **CI/CD**: GitHub Actions — lint (Ruff), type-check (mypy), build, unit tests
- **Security scanning**: Bandit (SAST), Safety (CVE scan), TruffleHog (secret detection)
- **E2E testing**: Playwright tests for auth flow, chat, document upload, offline mode
- **Prometheus + Grafana**: Request metrics, latency, and error rate dashboards

### 📱 Frontend — PWA + Offline Mode
- **Progressive Web App**: Installable on mobile and desktop
- **Service Worker**: Three caching strategies (Cache-First, Network-First, SWR)
- **Offline banner**: Detects network loss and shows graceful degradation
- **Update banner**: Notifies users when a new version is deployed
- **Voice input**: Web Speech API microphone + text-to-speech playback
- **EvalBadge**: Animated quality score ring shows RAG scoring per response

---

## Quick Start

### Option A — Docker (Recommended)

```bash
# 1. Clone and copy env config
git clone https://github.com/your-org/rag-chatbot.git
cd rag-chatbot
cp .env.example backend/.env
# Edit backend/.env with your real API keys

# 2. Boot the entire stack
docker compose up --build

# Services:
#   Frontend  → http://localhost
#   Backend   → http://localhost:8000
#   Prometheus → http://localhost:9090
#   Grafana   → http://localhost:3000  (admin/admin)
```

### Option B — Local Development

See [SETUP.md](./SETUP.md) for full step-by-step instructions.

---

## Project Structure

```
├── backend/
│   ├── app/
│   │   ├── api/           # FastAPI routers (chat, docs, auth, evaluation…)
│   │   ├── evaluation/    # LLM-judge RAG quality scoring
│   │   ├── middleware/    # Auth, DLP, rate limiting, CORS, tracing
│   │   ├── models/        # Pydantic schemas
│   │   ├── security/      # Auth, prompt guard, input sanitizer
│   │   ├── services/      # Agent, multimodal, chat, document, embedding…
│   │   └── utils/         # Secrets, magic bytes
│   ├── tests/             # Unit tests (pytest)
│   ├── Dockerfile
│   └── requirements.txt
│
├── frontend/
│   ├── public/
│   │   ├── manifest.json  # PWA manifest
│   │   └── sw.js          # Service Worker
│   ├── src/
│   │   ├── components/    # ChatInterface, EvalBadge, InstallPrompt, VoiceInput…
│   │   ├── pages/         # Chat, Documents, Dashboard, Login
│   │   └── services/      # API clients
│   ├── tests/e2e/         # Playwright E2E tests
│   ├── Dockerfile
│   └── playwright.config.js
│
├── .github/workflows/
│   ├── ci.yml             # Lint, test, build
│   ├── security.yml       # Bandit, npm audit, TruffleHog
│   └── e2e.yml            # Playwright E2E
│
├── docker-compose.yml
└── prometheus.yml
```

---

## Environment Variables

See [`.env.example`](./.env.example) for a complete reference. Required keys:

| Variable | Description |
|---|---|
| `OPENAI_API_KEY` | OpenAI API key (chat + embeddings + vision) |
| `PINECONE_API_KEY` | Pinecone vector database key |
| `PINECONE_INDEX_NAME` | Name of the Pinecone index |
| `FIREBASE_*` | Firebase project credentials (6 vars) |
| `VITE_APP_URL` | Frontend URL for CORS (e.g. `http://localhost:5173`) |
| `REDIS_URL` | Redis connection string |

---

## Running Tests

```bash
# Backend unit tests
cd backend
pip install pytest pytest-asyncio
pytest tests/ -v

# Frontend E2E tests (requires dev servers running)
cd frontend
npm run test:e2e

# With auth (set credentials for full coverage)
PLAYWRIGHT_USER_EMAIL=you@example.com \
PLAYWRIGHT_USER_PASSWORD=yourpassword \
npm run test:e2e
```