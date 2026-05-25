import os
os.environ["TF_ENABLE_ONEDNN_OPTS"] = "0"
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from starlette.responses import Response
from app.api import auth, documents, chat, feedback, analytics, external_api, billing, webhooks
from app.api import evaluation as evaluation_api
from app.config import settings
from app.middleware.auth import AuthMiddleware
from app.middleware.dlp import DLPMiddleware
from app.middleware.rate_limiter import limiter, custom_rate_limit_exceeded_handler
from app.middleware.trace_logging import TraceLoggingMiddleware
from app.middleware.cors import setup_cors_and_security


def _configure_structlog() -> None:
    """Structured JSON logs (one object per line) for ingestion by log aggregators."""

    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", key="timestamp"),
            structlog.processors.JSONRenderer(),
        ],
        cache_logger_on_first_use=True,
    )


_configure_structlog()

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="RAG-based Document Q&A Chatbot API"
)

# Rate limiting
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, custom_rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

# Attach auth context (user_id and role) to request.state
app.add_middleware(AuthMiddleware)

# PII / DLP redaction — scrub sensitive data before it reaches handlers or LLMs
app.add_middleware(DLPMiddleware)

# Configure strict CORS and Security Headers
setup_cors_and_security(app)

# Outermost: request tracing + structured access logs
app.add_middleware(TraceLoggingMiddleware)

# Include routers
app.include_router(auth.router,         prefix="/api/auth",       tags=["authentication"])
app.include_router(documents.router,    prefix="/api/documents",   tags=["documents"])
app.include_router(chat.router,         prefix="/api/chat",        tags=["chat"])
app.include_router(feedback.router,     prefix="/api/feedback",    tags=["feedback"])
app.include_router(analytics.router,    prefix="/api/analytics",   tags=["analytics"])
app.include_router(external_api.router, prefix="/external",        tags=["external_api"])
app.include_router(billing.router,      prefix="/api/billing",     tags=["billing"])
app.include_router(webhooks.router,     prefix="/api/webhooks",    tags=["webhooks"])
app.include_router(evaluation_api.router, prefix="/api/evaluation", tags=["evaluation"])


@app.get("/")
async def root():
    return {
        "message": "RAG Document Q&A Chatbot API",
        "version": settings.APP_VERSION
    }


@app.get("/health", include_in_schema=False)
@limiter.exempt
async def health_check():
    """Readiness probe — checks Redis connectivity."""
    import redis.asyncio as aioredis
    status = {"api": "healthy", "redis": "unknown"}
    try:
        r = aioredis.from_url(settings.REDIS_URL, socket_connect_timeout=2)
        await r.ping()
        await r.aclose()
        status["redis"] = "healthy"
    except Exception as exc:
        status["redis"] = f"unhealthy: {exc}"
    overall = "healthy" if all(v == "healthy" for v in status.values()) else "degraded"
    return {"status": overall, "components": status}


@app.get("/metrics")
@limiter.exempt
async def metrics():
    """Prometheus scrape endpoint."""

    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
