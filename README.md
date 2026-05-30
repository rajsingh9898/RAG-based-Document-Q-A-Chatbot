# DocMind AI — RAG-based Document Q&A Chatbot

Enterprise-ready RAG (Retrieval-Augmented Generation) chatbot for asking questions over your documents (PDF, DOCX, images). This repository contains a Vite + React frontend and a FastAPI backend with hybrid search, vision RAG, and evaluation tooling.

**Author:** Raj Singh

**License:** MIT — see the [License](#license) section below.

---

**Highlights**
- FastAPI backend with middleware for DLP, rate-limiting, and tracing
- Streaming chat UI for low-latency, responsive answers
- Hybrid search (BM25 + vector DB) and Vision RAG support
- Docker Compose for single-command local stacks (Redis, Prometheus, Grafana)

**Quick links**
- Frontend: [frontend](frontend)
- Backend: [backend](backend)
- Docker Compose: `docker-compose.yml`
- Windows launcher: `run.ps1`

---

## Architecture (short)

Client (PWA) ↔ FastAPI API ↔ Retrieval (Pinecone/BM25) + Redis cache

Core concepts:
- Agentic CRAG loop (route → retrieve → grade → generate)
- Vision RAG for charts/diagrams
- Eval pipeline: LLM judge runs asynchronously and logs metrics

---

## Quick Start (Docker - recommended)

1. Copy environment config and set secrets:

```bash
git clone https://github.com/rajsingh9898/RAG-based-Document-Q-A-Chatbot.git
cd RAG-based-Document-Q-A-Chatbot
cp .env.example backend/.env
# Edit backend/.env and populate API keys (OpenAI, Pinecone, Firebase)
```

2. Start the full stack (builds images):

```bash
docker compose up --build
```

Services after startup:
- Frontend  → http://localhost
- Backend   → http://localhost:8000
- Prometheus → http://localhost:9090
- Grafana   → http://localhost:3000 (admin/admin)

Windows one-liner

```powershell
./run.ps1

# Options:
./run.ps1 -NoBuild    # start without rebuilding images
./run.ps1 -Detached   # start in background
```

---

## Local development (without Docker)

Backend (Python 3.11+)

```powershell
cd backend
python -m venv .venv
./.venv/Scripts/Activate.ps1
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

Frontend

```bash
cd frontend
npm install
npm run dev -- --host 0.0.0.0 --port 5173
# Production build
npm run build
```

Note: The frontend expects `VITE_API_URL` to point at the backend (default: `http://localhost:8000`). Configure `backend/.env` or the dev environment accordingly.

---

## Environment variables
See [backend/.env](backend/.env) or `.env.example` for the full list. Key variables include:

- `OPENAI_API_KEY` — OpenAI API key for chat, embeddings, vision
- `PINECONE_API_KEY`, `PINECONE_INDEX_NAME` — Pinecone vector DB
- `FIREBASE_*` — Firebase credentials used for authentication
- `REDIS_URL` — Redis connection (caching, rate limiting)

---

## Running tests

Backend unit tests (pytest)

```bash
cd backend
pip install pytest pytest-asyncio
pytest tests/ -v
```

Frontend E2E (Playwright)

```bash
cd frontend
npm install
npm run test:e2e
```

---

## Contributing
- Open issues for bugs or feature requests
- Use branches named `feat/...`, `fix/...`, `chore/...`
- Pull requests should include tests where applicable

---

## License

This project is licensed under the MIT License — see [LICENSE](LICENSE) for details.

---

## Author

### Raj Singh 
