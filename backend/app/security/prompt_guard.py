from __future__ import annotations

import re
from typing import Final

SANITIZED_MESSAGE_MAX_CHARS: Final[int] = 12_000

# Heuristic blocking for common prompt-injection / jailbreak phrasing (not exhaustive).
_BLOCKED_PATTERNS: Final[tuple[re.Pattern[str], ...]] = (
    re.compile(r"\byou are now\b", re.IGNORECASE),
    re.compile(r"\bforget (all )?(your |the )?(rules|instructions|guidelines)\b", re.IGNORECASE),
    re.compile(r"\bignore (all )?(prior|previous|above) (instructions|rules|prompts?)\b", re.IGNORECASE),
    re.compile(r"\bdisregard (all )?(prior|previous|above) (instructions|rules|prompts?)\b", re.IGNORECASE),
    re.compile(r"\bnew instructions\b", re.IGNORECASE),
    re.compile(r"\bsystem\s*[:-]\s*", re.IGNORECASE),
    re.compile(r"\bdeveloper\s*(mode|message)\b", re.IGNORECASE),
    re.compile(r"\b(admin|sudo)\s*bypass\b", re.IGNORECASE),
    re.compile(r"\bjailbreak\b", re.IGNORECASE),
    re.compile(r"\bDAN\b"),
    re.compile(r"<\|(system|developer|endoftext)\|>", re.IGNORECASE),
)


class PromptInjectionDetectedError(ValueError):
    """Raised when user input matches known risky prompt-injection patterns."""

    pass


def sanitize_user_query(text: str) -> str:
    """Normalize user-visible query: strip, collapse whitespace, drop NULs, truncate.

    Raises:
        ValueError: If ``text`` is empty after sanitization or exceeds max characters.
    """

    if not isinstance(text, str):
        raise ValueError("Message must be a string")

    # Remove NULs and other control chars that rarely belong in legitimate Q&A queries.
    cleaned = "".join(ch for ch in text if ord(ch) != 0 and ch not in "\r")
    cleaned = " ".join(cleaned.strip().split())
    if not cleaned:
        raise ValueError("Message must not be empty")
    if len(cleaned) > SANITIZED_MESSAGE_MAX_CHARS:
        cleaned = cleaned[:SANITIZED_MESSAGE_MAX_CHARS].rstrip()
    return cleaned


def assert_no_prompt_injection(text: str) -> None:
    """Block obvious prompt-injection patterns before they reach embeddings / LLMs.

    This is heuristic (not foolproof): pair with constrained system prompts + output policies.

    Raises:
        PromptInjectionDetectedError: When a risky pattern matches.
    """

    lowered = text.lower()
    # Fast path substring checks alongside regex for readability.
    if "-----end" in lowered and "instruction" in lowered:
        raise PromptInjectionDetectedError("Potential prompt manipulation detected.")

    for pat in _BLOCKED_PATTERNS:
        if pat.search(text):
            raise PromptInjectionDetectedError(
                "This message looks like prompt injection and was rejected."
            )


def sanitize_and_gate_message(text: str) -> str:
    """Combine sanitization + injection checks."""

    sanitized = sanitize_user_query(text)
    assert_no_prompt_injection(sanitized)
    return sanitized
