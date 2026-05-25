"""
Input Validation and Sanitization Middleware
Provides robust validation for inputs to prevent injection, restrict payload size,
and sanitize string content (including HTML stripping).
"""

import html
import re
from typing import Final, List, Optional
from fastapi import UploadFile, HTTPException
from pydantic import BaseModel, Field, validator, field_validator
from bs4 import BeautifulSoup

MAX_QUERY_LENGTH: Final[int] = 1000
MAX_FILE_SIZE: Final[int] = 20 * 1024 * 1024  # 20MB
ALLOWED_FILE_TYPES: Final[List[str]] = ["pdf", "docx", "txt"]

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

def sanitize_html(text: str) -> str:
    """Removes HTML/script tags from string inputs."""
    if not text:
        return text
    # BeautifulSoup will strip HTML tags
    soup = BeautifulSoup(text, "html.parser")
    cleaned_text = soup.get_text(separator=" ")
    return html.unescape(cleaned_text).strip()

def check_prompt_injection(text: str) -> None:
    """Blocks obvious prompt-injection patterns."""
    lowered = text.lower()
    if "-----end" in lowered and "instruction" in lowered:
        raise ValueError("Potential prompt manipulation detected.")

    for pat in _BLOCKED_PATTERNS:
        if pat.search(text):
            raise ValueError("This message looks like prompt injection and was rejected.")

def validate_and_sanitize_query(text: str) -> str:
    """Validates length, sanitizes HTML, and checks for prompt injection."""
    if len(text) > MAX_QUERY_LENGTH:
        raise ValueError(f"Query exceeds maximum length of {MAX_QUERY_LENGTH} characters")
    
    sanitized = sanitize_html(text)
    
    # Remove NULs and other control chars
    sanitized = "".join(ch for ch in sanitized if ord(ch) != 0 and ch not in "\r")
    sanitized = " ".join(sanitized.strip().split())
    
    if not sanitized:
        raise ValueError("Message must not be empty after sanitization")
    
    check_prompt_injection(sanitized)
    return sanitized

async def validate_uploaded_file(file: UploadFile) -> None:
    """Validates file type and size."""
    if not file.filename or "." not in file.filename:
        raise HTTPException(status_code=400, detail="Filename must include an extension")
    
    file_extension = file.filename.rsplit(".", 1)[-1].lower()
    if file_extension not in ALLOWED_FILE_TYPES:
        raise HTTPException(status_code=400, detail=f"File type {file_extension} not allowed. Must be one of: {', '.join(ALLOWED_FILE_TYPES)}")
    
    # Read the file to check its size
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail=f"File size exceeds maximum of {MAX_FILE_SIZE} bytes")
    
    # Reset file cursor so it can be read again downstream
    await file.seek(0)

# Pydantic v2 Models for request validation
class SafeChatRequest(BaseModel):
    message: str = Field(..., max_length=MAX_QUERY_LENGTH)
    conversation_id: Optional[str] = None
    document_ids: Optional[List[str]] = None
    custom_prompt: Optional[str] = None
    model: Optional[str] = None

    @field_validator('message')
    @classmethod
    def sanitize_message(cls, v: str) -> str:
        return validate_and_sanitize_query(v)
        
    @field_validator('custom_prompt')
    @classmethod
    def sanitize_prompt(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            return validate_and_sanitize_query(v)
        return v
