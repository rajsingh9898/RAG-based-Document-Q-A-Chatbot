# RAG-based Document Q&A Chatbot

• Built an end-to-end RAG pipeline with FastAPI, Pinecone, and OpenAI embeddings to answer questions over uploaded documents.
• Implemented document chunking, semantic retrieval, and streaming chat responses for fast, context-aware answers.
• Delivered a React + Tailwind web app with Firebase auth, multi-document support, and per-user document storage.

## Overview

A modern document Q&A chatbot that uses Retrieval-Augmented Generation (RAG) to provide intelligent answers based on uploaded documents.

## Tech Stack

- **Frontend**: React + Tailwind CSS + Vite
- **Backend**: FastAPI (Python)
- **Vector Database**: Pinecone
- **Embeddings**: OpenAI text-embedding-3-small
- **LLM**: OpenAI GPT-4
- **Authentication**: Firebase
- **Document Processing**: PyPDF2, python-docx, tiktoken

## Features

• Document upload support for PDF, DOCX, and TXT files.
• Streaming chat UI with semantic search over embedded document chunks.
• Firebase authentication with per-user document storage and feedback capture.
• Analytics, conversation history, quota tracking, and prompt customization.
• Team workspaces, role-based access control, API key management, and integrations.
• Voice input support for a more flexible chat experience.

## Project Structure

```
RAG-based Document Q&A Chatbot/
├── frontend/                 # React + Tailwind frontend
│   ├── src/
│   │   ├── components/      # React components
│   │   ├── pages/          # Page components
│   │   ├── services/       # API services
│   │   ├── context/        # React context
│   │   └── utils/          # Utility functions
│   ├── public/
│   └── package.json
├── backend/                 # FastAPI backend
│   ├── app/
│   │   ├── api/            # API routes
│   │   ├── models/         # Database models
│   │   ├── services/       # Business logic
│   │   └── utils/          # Utility functions
│   ├── requirements.txt
│   └── main.py
├── .env.example            # Environment variables template
└── README.md
```

## Setup Instructions

### Prerequisites
- Node.js 18+
- Python 3.10+
- OpenAI API key
- Pinecone API key
- Firebase project

### Backend Setup

1. Navigate to backend directory:
```bash
cd backend
```

2. Create virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Create `.env` file:
```
OPENAI_API_KEY=your_openai_api_key
PINECONE_API_KEY=your_pinecone_api_key
PINECONE_INDEX_NAME=rag-documents
FIREBASE_API_KEY=your_firebase_api_key
FIREBASE_PROJECT_ID=your_firebase_project_id
```

5. Run the backend:
```bash
uvicorn main:app --reload --port 8000
```

### Frontend Setup

1. Navigate to frontend directory:
```bash
cd frontend
```

2. Install dependencies:
```bash
npm install
```

3. Create `.env` file:
```
VITE_API_URL=http://localhost:8000
VITE_FIREBASE_API_KEY=your_firebase_api_key
VITE_FIREBASE_AUTH_DOMAIN=your_firebase_project_id.firebaseapp.com
VITE_FIREBASE_PROJECT_ID=your_firebase_project_id
VITE_FIREBASE_STORAGE_BUCKET=your_firebase_project_id.appspot.com
VITE_FIREBASE_MESSAGING_SENDER_ID=your_sender_id
VITE_FIREBASE_APP_ID=your_firebase_app_id
```

4. Run the frontend:
```bash
npm run dev
```

## API Endpoints

### Authentication
- `POST /api/auth/register` - Register new user
- `POST /api/auth/login` - Login user
- `POST /api/auth/verify` - Verify Firebase token

### Documents
- `POST /api/documents/upload` - Upload document
- `GET /api/documents` - List user documents
- `DELETE /api/documents/{document_id}` - Delete document

### Chat
- `POST /api/chat` - Send message and get response
- `GET /api/chat/history` - Get conversation history

### Feedback
- `POST /api/feedback` - Submit feedback on response

## Environment Variables

See `.env.example` for all required environment variables.

## License

MIT
