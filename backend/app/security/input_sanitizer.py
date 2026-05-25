"""
Enhanced Input Sanitizer
========================
A single authoritative module for all user-input sanitization in the backend.
Combines HTML stripping, control-character removal, Unicode normalization,
length enforcement, and prompt-injection blocking.

Usage:
    from app.security.input_sanitizer import InputSanitizer

    safe_message = InputSanitizer.sanitize_chat_message(raw_input)
    safe_filename = InputSanitizer.sanitize_filename(raw_filename)
"""

from __future__ import annotations

import html
import re
import unicodedata
from typing import Final

# ─── Constants ──────────────────────────────────────────────────────────────

MAX_CHAT_MESSAGE_CHARS: Final[int] = 12_000
MAX_FILENAME_CHARS: Final[int] = 255
MAX_CUSTOM_PROMPT_CHARS: Final[int] = 4_000
MAX_CONVERSATION_ID_CHARS: Final[int] = 128

# ─── Prompt-injection pattern bank ──────────────────────────────────────────

_INJECTION_PATTERNS: Final[tuple[re.Pattern[str], ...]] = (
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
    # Token smuggling via unusual Unicode
    re.compile(r"[\u202e\u200b\u200c\u200d\u2028\u2029]"),  # RTL override, zero-width chars
)

# Filename traversal / injection patterns
_FILENAME_DANGEROUS: Final[re.Pattern[str]] = re.compile(
    r"\.\.|[/\\<>:\"|?*\x00-\x1f]"
)


class PromptInjectionError(ValueError):
    """Raised when a user message matches a known prompt-injection pattern."""


class InputSanitizer:
    """
    Stateless utility class — all methods are class-level for easy import.
    """

    # ── Chat messages ─────────────────────────────────────────────────────────

    @classmethod
    def sanitize_chat_message(cls, text: str, *, max_chars: int = MAX_CHAT_MESSAGE_CHARS) -> str:
        """
        Full pipeline: normalize → strip HTML → strip control chars → truncate → injection check.

        Raises:
            ValueError: if the message is empty after sanitization.
            PromptInjectionError: if a prompt-injection pattern is detected.
        """
        text = cls._base_clean(text, max_chars=max_chars)
        cls._assert_no_injection(text)
        return text

    # ── Custom prompts (system-level, less strict injection blocking) ──────────

    @classmethod
    def sanitize_custom_prompt(cls, text: str) -> str:
        """
        Sanitize a user-supplied custom system prompt.
        Strips HTML and control chars but does NOT block injection patterns
        (the user is intentionally customising the system prompt).
        """
        return cls._base_clean(text, max_chars=MAX_CUSTOM_PROMPT_CHARS)

    # ── Filenames ─────────────────────────────────────────────────────────────

    @classmethod
    def sanitize_filename(cls, filename: str) -> str:
        """
        Strips path traversal sequences and dangerous shell characters.

        Raises:
            ValueError: if the filename is empty or missing an extension after sanitization.
        """
        if not isinstance(filename, str):
            raise ValueError("Filename must be a string")

        # NFKC normalization collapses look-alike Unicode characters
        name = unicodedata.normalize("NFKC", filename)
        # Strip dangerous chars and path components
        name = _FILENAME_DANGEROUS.sub("_", name)
        # Trim to safe length
        name = name[:MAX_FILENAME_CHARS].strip()

        if not name:
            raise ValueError("Filename is empty after sanitization")
        if "." not in name:
            raise ValueError("Filename must include an extension")

        return name

    # ── Conversation / document IDs ────────────────────────────────────────────

    @classmethod
    def sanitize_id(cls, value: str, field_name: str = "id") -> str:
        """
        Ensure an ID contains only safe characters (alphanumeric, hyphens, underscores).

        Raises:
            ValueError: if the ID contains invalid characters.
        """
        if not isinstance(value, str):
            raise ValueError(f"{field_name} must be a string")
        value = value.strip()[:MAX_CONVERSATION_ID_CHARS]
        if not re.fullmatch(r"[A-Za-z0-9\-_]+", value):
            raise ValueError(f"{field_name} contains invalid characters")
        return value

    # ── Internal helpers ───────────────────────────────────────────────────────

    @classmethod
    def _base_clean(cls, text: str, *, max_chars: int) -> str:
        if not isinstance(text, str):
            raise ValueError("Input must be a string")

        # 1. NFKC Unicode normalization (collapses lookalike chars, full-width letters, etc.)
        text = unicodedata.normalize("NFKC", text)

        # 2. Strip HTML tags and unescape entities
        try:
            from bs4 import BeautifulSoup
            text = BeautifulSoup(text, "html.parser").get_text(separator=" ")
        except ImportError:
            # Fallback: crude tag stripper if bs4 not installed
            text = re.sub(r"<[^>]+>", " ", text)
        text = html.unescape(text)

        # 3. Remove null bytes, carriage returns, and Unicode control characters
        text = "".join(
            ch for ch in text
            if ch == "\n" or ch == "\t" or (not unicodedata.category(ch).startswith("C"))
        )

        # 4. Collapse excess whitespace (preserve single newlines for readability)
        text = re.sub(r"[ \t]{2,}", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        text = text.strip()

        if not text:
            raise ValueError("Input must not be empty after sanitization")

        # 5. Truncate to maximum length
        if len(text) > max_chars:
            text = text[:max_chars].rstrip()

        return text

    @classmethod
    def _assert_no_injection(cls, text: str) -> None:
        """Check for known prompt-injection/jailbreak patterns."""
        lowered = text.lower()

        # Fast substring check (avoids running all regexes every time)
        if "-----end" in lowered and "instruction" in lowered:
            raise PromptInjectionError("Potential prompt manipulation detected.")

        for pattern in _INJECTION_PATTERNS:
            if pattern.search(text):
                raise PromptInjectionError(
                    "This message was blocked by the content safety filter."
                )
