"""
DLP (Data Loss Prevention) Middleware — PII Redaction.

Scrubs personally identifiable information from incoming request bodies BEFORE
they are processed or forwarded to external APIs (OpenAI, Pinecone, etc.).

Detects and replaces:
  • Credit/debit card numbers   → [REDACTED-CARD]
  • Social Security Numbers     → [REDACTED-SSN]
  • Email addresses             → [REDACTED-EMAIL]
  • Phone numbers (US/intl)     → [REDACTED-PHONE]
  • IPv4 addresses              → [REDACTED-IP]
  • Passport numbers            → [REDACTED-PASSPORT]
  • AWS access keys             → [REDACTED-AWS-KEY]
  • Generic API/secret keys     → [REDACTED-API-KEY]

Design decisions:
  - Regex-only (no Presidio dependency) for zero-overhead startup.
  - Only mutates JSON request bodies on sensitive endpoints; pass-through for others.
  - Logs a WARNING (without the actual PII) whenever redaction occurs.
  - Returns 400 if a critical secret pattern (AWS key, API key) is detected in a chat
    message — these almost certainly represent accidental secret leakage by the user.
"""

from __future__ import annotations

import json
import logging
import re
from typing import Awaitable, Callable, Pattern

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

logger = logging.getLogger(__name__)


# ─── Regex patterns ────────────────────────────────────────────────────────────

_PATTERNS: list[tuple[str, Pattern[str], str, bool]] = [
    # (name, compiled_pattern, replacement, is_critical)
    (
        "credit_card",
        re.compile(r"\b(?:4[0-9]{12}(?:[0-9]{3})?|5[1-5][0-9]{14}|3[47][0-9]{13}|6(?:011|5[0-9]{2})[0-9]{12})\b"),
        "[REDACTED-CARD]",
        False,
    ),
    (
        "ssn",
        re.compile(r"\b(?!0{3})(?!6{3})[0-8]\d{2}-(?!0{2})\d{2}-(?!0{4})\d{4}\b"),
        "[REDACTED-SSN]",
        False,
    ),
    (
        "email",
        re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b"),
        "[REDACTED-EMAIL]",
        False,
    ),
    (
        "phone",
        re.compile(
            r"(?:\+?1[-.\s]?)?(?:\(?\d{3}\)?[-.\s]?)?\d{3}[-.\s]?\d{4}"
            r"|\+\d{1,3}[-.\s]?\(?\d{1,4}\)?[-.\s]?\d{4,14}"
        ),
        "[REDACTED-PHONE]",
        False,
    ),
    (
        "ipv4",
        re.compile(
            r"\b(?:(?:25[0-5]|2[0-4]\d|[01]?\d\d?)\.){3}(?:25[0-5]|2[0-4]\d|[01]?\d\d?)\b"
        ),
        "[REDACTED-IP]",
        False,
    ),
    (
        "passport",
        re.compile(r"\b[A-Z]{1,2}\d{6,9}\b"),
        "[REDACTED-PASSPORT]",
        False,
    ),
    (
        "aws_access_key",
        # Allow common AWS access key prefixes + 16-20 alphanumeric chars
        re.compile(r"\b(?:AKIA|AIPA|ASIA|AROA|ANPA|ANVA|APKA)[A-Z0-9]{16,20}\b"),
        "[REDACTED-AWS-KEY]",
        True,  # critical — block on chat
    ),
    (
        "generic_api_key",
        re.compile(r"\b(?:sk|pk|rk|api|secret|token)[-_](?:live|test|prod|dev)?[A-Za-z0-9_\-]{20,}\b", re.IGNORECASE),
        "[REDACTED-API-KEY]",
        True,  # critical — block on chat
    ),
]

# Endpoints whose JSON bodies should be scanned
_SENSITIVE_ENDPOINTS: frozenset[str] = frozenset({
    "/api/chat",
    "/api/documents",
    "/api/feedback",
})


def redact_text(text: str) -> tuple[str, list[str]]:
    """
    Apply all PII patterns to *text* and return (redacted_text, list_of_hit_names).
    Does NOT log or raise — pure transformation.
    """
    hits: list[str] = []
    for name, pattern, replacement, _ in _PATTERNS:
        new_text, n_subs = pattern.subn(replacement, text)
        if n_subs:
            hits.append(name)
            text = new_text
    return text, hits


def has_critical_pii(text: str) -> list[str]:
    """Return names of *critical* (secret-leakage) patterns found in text."""
    return [name for name, pattern, _, is_critical in _PATTERNS if is_critical and pattern.search(text)]


class DLPMiddleware(BaseHTTPMiddleware):
    """
    Starlette middleware that redacts PII from request bodies before they reach
    route handlers.
    """

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        # Only scan JSON bodies on sensitive endpoints
        path = request.url.path
        is_sensitive = any(path.startswith(ep) for ep in _SENSITIVE_ENDPOINTS)
        content_type = request.headers.get("content-type", "")

        if is_sensitive and "application/json" in content_type:
            try:
                body_bytes = await request.body()
                body_str = body_bytes.decode("utf-8", errors="replace")
                body_json = json.loads(body_str)

                # Check for critical secret leakage in chat messages
                chat_message = ""
                if isinstance(body_json, dict):
                    chat_message = body_json.get("message", "")

                if chat_message:
                    critical_hits = has_critical_pii(str(chat_message))
                    if critical_hits:
                        logger.warning(
                            "DLP: Critical PII pattern(s) detected in chat message",
                            extra={"patterns": critical_hits, "path": path},
                        )
                        return JSONResponse(
                            {
                                "detail": (
                                    "Your message appears to contain sensitive credentials "
                                    f"({', '.join(critical_hits)}). Please remove them before sending."
                                )
                            },
                            status_code=400,
                        )

                # Redact body JSON recursively
                redacted_json, all_hits = _redact_json(body_json)

                if all_hits:
                    logger.warning(
                        "DLP: PII redacted from request body",
                        extra={"patterns": list(set(all_hits)), "path": path},
                    )

                # Re-inject the redacted body into the request scope
                redacted_bytes = json.dumps(redacted_json).encode("utf-8")
                request = _patch_request_body(request, redacted_bytes)

            except (json.JSONDecodeError, UnicodeDecodeError):
                pass  # Non-JSON or binary body — skip

        return await call_next(request)


# ─── Helpers ───────────────────────────────────────────────────────────────────

def _redact_json(obj: object) -> tuple[object, list[str]]:
    """Recursively walk a JSON-deserialized object and redact PII strings."""
    hits: list[str] = []

    if isinstance(obj, str):
        redacted, h = redact_text(obj)
        hits.extend(h)
        return redacted, hits

    if isinstance(obj, dict):
        new_dict = {}
        for k, v in obj.items():
            new_v, h = _redact_json(v)
            hits.extend(h)
            new_dict[k] = new_v
        return new_dict, hits

    if isinstance(obj, list):
        new_list = []
        for item in obj:
            new_item, h = _redact_json(item)
            hits.extend(h)
            new_list.append(new_item)
        return new_list, hits

    return obj, hits  # int, float, bool, None — pass through


def _patch_request_body(request: Request, new_body: bytes) -> Request:
    """
    Return a new Request whose body bytes are replaced.
    We monkey-patch _body because Starlette caches the body in _body after the
    first read via request.body().
    """
    request._body = new_body  # type: ignore[attr-defined]
    return request
