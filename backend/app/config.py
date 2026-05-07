from __future__ import annotations

from typing import List, Literal, Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment variables.

    In production, secrets should be injected via a secrets manager and provided
    to the runtime as environment variables (never committed to the repo).
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=True,
        extra="ignore"
    )
    
    # App Configuration
    APP_NAME: str = "RAG Document Q&A"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: Literal["dev", "staging", "prod"] = "dev"
    DEBUG: bool = True
    
    # OpenAI Configuration
    OPENAI_API_KEY: str = ""
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"
    OPENAI_CHAT_MODEL: str = "gpt-4"
    
    # Pinecone Configuration
    PINECONE_API_KEY: str = ""
    PINECONE_INDEX_NAME: str = "rag-documents"
    PINECONE_ENVIRONMENT: str = "us-east-1-aws"
    
    # Firebase Configuration
    FIREBASE_API_KEY: str = ""
    FIREBASE_PROJECT_ID: str = ""
    FIREBASE_AUTH_DOMAIN: str = ""
    FIREBASE_STORAGE_BUCKET: str = ""
    FIREBASE_MESSAGING_SENDER_ID: str = ""
    FIREBASE_APP_ID: str = ""
    # Path to Firebase Admin SDK service account JSON. Prefer mounting a secret file.
    FIREBASE_SERVICE_ACCOUNT_PATH: Optional[str] = None
    
    # CORS Configuration
    # In production, set this to your deployed frontend domain(s) only.
    CORS_ORIGINS: List[str] = ["http://localhost:5173"]
    
    # Redis Configuration (rate limiting + cache + celery broker/backends)
    REDIS_URL: str = "redis://localhost:6379/0"
    RATE_LIMIT_DEFAULT: str = "60/minute"
    
    # Document Processing
    MAX_FILE_SIZE: int = 20 * 1024 * 1024  # 20MB
    # Extension whitelist. Keep tight for security; add more types deliberately.
    ALLOWED_FILE_TYPES: List[str] = ["pdf", "docx", "txt"]
    CHUNK_SIZE: int = 1000
    CHUNK_OVERLAP: int = 200


settings = Settings()
