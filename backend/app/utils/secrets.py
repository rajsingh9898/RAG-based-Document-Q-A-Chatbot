"""
Secrets Management
Provides a wrapper around environment variables to ensure all required secrets
are present on startup. Raises ConfigurationError if any are missing.
Never logs secret values.
"""

import os
from pydantic import Field, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict


class ConfigurationError(Exception):
    """Exception raised for missing or invalid configuration."""
    pass


class Secrets(BaseSettings):
    """
    Validates and loads application secrets and configuration.
    Fails fast on application startup if required variables are missing.
    """
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )

    # App Config
    APP_NAME: str = Field(default="RAG Document Q&A")
    APP_VERSION: str = Field(default="1.0.0")
    ENVIRONMENT: str = Field(default="dev")
    VITE_APP_URL: str = Field(..., description="Frontend URL for CORS")

    # OpenAI
    OPENAI_API_KEY: str = Field(..., min_length=1, description="OpenAI API Key")
    OPENAI_EMBEDDING_MODEL: str = Field(default="text-embedding-3-small")
    OPENAI_CHAT_MODEL: str = Field(default="gpt-4")

    # Pinecone
    PINECONE_API_KEY: str = Field(..., min_length=1, description="Pinecone API Key")
    PINECONE_INDEX_NAME: str = Field(..., min_length=1, description="Pinecone Index Name")
    PINECONE_ENVIRONMENT: str = Field(default="us-east-1-aws")

    # Firebase
    FIREBASE_API_KEY: str = Field(..., min_length=1)
    FIREBASE_PROJECT_ID: str = Field(..., min_length=1)
    FIREBASE_AUTH_DOMAIN: str = Field(..., min_length=1)
    FIREBASE_STORAGE_BUCKET: str = Field(..., min_length=1)
    FIREBASE_MESSAGING_SENDER_ID: str = Field(..., min_length=1)
    FIREBASE_APP_ID: str = Field(..., min_length=1)

    # Redis (Upstash)
    REDIS_URL: str = Field(..., min_length=1, description="Redis URL for rate limiting and Celery")

    # LangSmith
    LANGSMITH_API_KEY: str | None = Field(default=None)


def load_secrets() -> Secrets:
    """
    Initialize and return secrets. Raises ConfigurationError if validation fails.
    """
    try:
        return Secrets()
    except ValidationError as e:
        # We only log the names of the missing/invalid fields, never their values.
        errors = [err["loc"][0] for err in e.errors()]
        error_msg = f"Missing or invalid required environment variables: {', '.join(map(str, errors))}"
        raise ConfigurationError(error_msg) from None


# Global secrets instance
secrets = load_secrets()

