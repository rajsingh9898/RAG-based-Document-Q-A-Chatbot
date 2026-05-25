"""
Magic-Bytes File Type Verification
===================================
Validates uploaded files by reading their actual binary signatures (magic bytes)
rather than trusting the file extension or MIME type reported by the browser.

This prevents attackers from uploading a malicious executable renamed as "report.pdf".

Supported formats:
  ┌────────────────────┬───────────────────────────────────────────────┐
  │ Extension          │ Magic bytes (hex prefix)                      │
  ├────────────────────┼───────────────────────────────────────────────┤
  │ pdf                │ %PDF- (25 50 44 46 2D)                        │
  │ docx / xlsx / pptx │ PK (50 4B) — ZIP-based Office Open XML        │
  │ txt                │ No magic bytes — checked for valid UTF-8      │
  │ png                │ 89 50 4E 47 0D 0A 1A 0A                       │
  │ jpg / jpeg         │ FF D8 FF                                      │
  └────────────────────┴───────────────────────────────────────────────┘
"""

from __future__ import annotations

from typing import Final

# ─── Signature registry ───────────────────────────────────────────────────────

# Each entry: (extension, magic_prefix_bytes)
# Multiple entries for the same extension means ANY match is accepted.
_SIGNATURES: Final[list[tuple[str, bytes]]] = [
    ("pdf",  b"%PDF-"),
    ("docx", b"PK\x03\x04"),   # Office Open XML (ZIP-based)
    ("docx", b"PK\x05\x06"),   # Empty ZIP (edge-case valid OOXML)
    ("xlsx", b"PK\x03\x04"),
    ("pptx", b"PK\x03\x04"),
    ("png",  b"\x89PNG\r\n\x1a\n"),
    ("jpg",  b"\xff\xd8\xff"),
    ("jpeg", b"\xff\xd8\xff"),
]

# Extensions that require UTF-8 text validation instead of magic bytes
_TEXT_EXTENSIONS: Final[frozenset[str]] = frozenset({"txt"})

# Number of bytes to read for signature matching
_READ_BYTES: Final[int] = 16


class UnsupportedFileTypeError(ValueError):
    """Raised when a file's content does not match its declared extension."""


def verify_magic_bytes(content: bytes, extension: str) -> None:
    """
    Verify that *content* matches the expected magic bytes for *extension*.

    Args:
        content: Raw file bytes (at least the first 16 bytes).
        extension: Lowercase file extension WITHOUT the leading dot (e.g. "pdf").

    Raises:
        UnsupportedFileTypeError: If the content does not match the expected signature.
    """
    ext = extension.lower().lstrip(".")

    # ── Text files: validate UTF-8 encoding ───────────────────────────────────
    if ext in _TEXT_EXTENSIONS:
        try:
            content[:4096].decode("utf-8")
        except UnicodeDecodeError as exc:
            raise UnsupportedFileTypeError(
                f"File declared as .{ext} but content is not valid UTF-8."
            ) from exc
        return

    # ── Binary files: check magic bytes ───────────────────────────────────────
    header = content[:_READ_BYTES]
    matching_extensions = {sig_ext for sig_ext, sig_bytes in _SIGNATURES if sig_ext == ext}

    if not matching_extensions:
        # Extension not in our registry — allow through (fail-open for unknown types)
        return

    for sig_ext, sig_bytes in _SIGNATURES:
        if sig_ext == ext and header.startswith(sig_bytes):
            return  # ✓ Signature matched

    raise UnsupportedFileTypeError(
        f"File content does not match expected format for .{ext}. "
        "Please upload a genuine file."
    )


def sniff_extension(content: bytes) -> str | None:
    """
    Attempt to detect the file type from its magic bytes alone.
    Returns the extension string (e.g. 'pdf') or None if unknown.
    """
    header = content[:_READ_BYTES]
    for ext, sig in _SIGNATURES:
        if header.startswith(sig):
            return ext
    # Check for UTF-8 text (heuristic: no null bytes in first 512 bytes)
    if b"\x00" not in content[:512]:
        try:
            content[:512].decode("utf-8")
            return "txt"
        except UnicodeDecodeError:
            pass
    return None
