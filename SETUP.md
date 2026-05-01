# Quick Setup Guide

## Prerequisites
- Node.js 18+ and npm
- Python 3.10+
- OpenAI API key
- Pinecone API key
- Firebase project

## Step 1: Set up Firebase

1. Go to [Firebase Console](https://console.firebase.google.com/)
2. Create a new project
3. Enable Authentication (Email/Password and Google providers)
4. Go to Project Settings > General > Your apps
5. Add a Web app and copy the configuration
6. Go to Project Settings > Service Accounts
7. Generate a new private key (for backend)

## Step 2: Set up Pinecone

1. Go to [Pinecone Console](https://app.pinecone.io/)
2. Create an account and get your API key
3. Create a new index with:
   - Name: `rag-documents`
   - Dimension: `1536` (for OpenAI embeddings)
   - Metric: `cosine`
   - Cloud: AWS
   - Region: us-east-1 (or your preferred region)

## Step 3: Set up OpenAI

1. Go to [OpenAI Platform](https://platform.openai.com/)
2. Create an API key
3. Ensure you have access to GPT-4 and text-embedding-3-small

## Step 4: Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On Mac/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Create .env file
cp ../.env.example .env

# Edit .env with your API keys
# OPENAI_API_KEY=your_openai_key
# PINECONE_API_KEY=your_pinecone_key
# FIREBASE_API_KEY=your_firebase_key
# etc.

# Run the backend
uvicorn main:app --reload --port 8000
```

## Step 5: Frontend Setup

Open a new terminal:

```bash
cd frontend

# Install dependencies
npm install

# Create .env file
cp .env.example .env

# Edit .env with your Firebase config
# VITE_FIREBASE_API_KEY=your_firebase_api_key
# VITE_FIREBASE_PROJECT_ID=your_firebase_project_id
# etc.

# Run the frontend
npm run dev
```

## Step 6: Access the Application

- Frontend: http://localhost:5173
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

## Testing the Application

1. Open http://localhost:5173 in your browser
2. Sign up or sign in with Firebase
3. Go to Documents page
4. Upload a PDF, DOCX, or TXT file
5. Go to Chat page
6. Select your uploaded document
7. Ask questions about your document

## Troubleshooting

### Backend Issues
- Make sure all environment variables are set in `backend/.env`
- Check that Python version is 3.10+
- Ensure all dependencies are installed

### Frontend Issues
- Clear browser cache if Firebase auth fails
- Check that all VITE_ environment variables are set in `frontend/.env`
- Ensure Node.js version is 18+

### Pinecone Issues
- Verify index name matches in `.env`
- Check that index dimension is 1536
- Ensure API key is valid

### OpenAI Issues
- Verify API key has sufficient credits
- Check that you have access to GPT-4 model
- Ensure embedding model is available in your account
