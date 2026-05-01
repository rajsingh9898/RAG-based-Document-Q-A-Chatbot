from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum


class UserRole(str, Enum):
    USER = "user"
    ADMIN = "admin"


class User(BaseModel):
    id: str
    email: str
    display_name: Optional[str] = None
    role: UserRole = UserRole.USER
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Document(BaseModel):
    id: str
    user_id: str
    filename: str
    file_type: str
    file_size: int
    chunk_count: int
    uploaded_at: datetime = Field(default_factory=datetime.utcnow)
    status: str = "processed"
    version: int = 1
    parent_document_id: Optional[str] = None


class DocumentVersion(BaseModel):
    id: str
    document_id: str
    version: int
    filename: str
    file_size: int
    uploaded_at: datetime = Field(default_factory=datetime.utcnow)
    change_summary: Optional[str] = None


class DocumentShare(BaseModel):
    id: str
    document_id: str
    shared_by: str
    shared_with: str
    permission: str = "read"  # "read" or "write"
    shared_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: Optional[datetime] = None


class ChatMessage(BaseModel):
    role: str  # "user" or "assistant"
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ChatRequest(BaseModel):
    message: str
    conversation_id: Optional[str] = None
    document_ids: Optional[List[str]] = None
    custom_prompt: Optional[str] = None
    model: Optional[str] = None


class ChatResponse(BaseModel):
    message_id: str
    conversation_id: str
    response: str
    sources: List[dict] = []
    confidence_score: Optional[float] = None
    follow_up_suggestions: List[str] = []
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class FeedbackType(str, Enum):
    THUMBS_UP = "thumbs_up"
    THUMBS_DOWN = "thumbs_down"


class Feedback(BaseModel):
    id: str
    message_id: str
    user_id: str
    feedback_type: FeedbackType
    comment: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class FeedbackRequest(BaseModel):
    message_id: str
    feedback_type: FeedbackType
    comment: Optional[str] = None


class TokenVerification(BaseModel):
    token: str


class TokenResponse(BaseModel):
    valid: bool
    user_id: Optional[str] = None
    email: Optional[str] = None

class Conversation(BaseModel):
    id: str
    user_id: str
    title: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class AnalyticsSummary(BaseModel):
    total_queries: int
    total_documents: int
    active_conversations: int
    storage_used_bytes: int
