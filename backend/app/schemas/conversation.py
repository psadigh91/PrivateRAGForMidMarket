"""Conversation and message schemas."""
from datetime import datetime
from typing import Optional, List, Dict, Any
from uuid import UUID
from pydantic import BaseModel, Field, ConfigDict


class MessageBase(BaseModel):
    """Base message schema."""
    role: str = Field(..., pattern="^(user|assistant|system)$")
    content: str


class MessageCreate(MessageBase):
    """Schema for creating a message."""
    conversation_id: UUID
    sources: Optional[List[Dict[str, Any]]] = None


class MessageResponse(MessageBase):
    """Schema for message response."""
    id: UUID
    conversation_id: UUID
    sources: Optional[List[Dict[str, Any]]] = None
    tokens_used: Optional[int] = None
    latency_ms: Optional[int] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ConversationBase(BaseModel):
    """Base conversation schema."""
    title: Optional[str] = None


class ConversationCreate(ConversationBase):
    """Schema for creating a conversation."""
    workspace_id: UUID


class ConversationResponse(ConversationBase):
    """Schema for conversation response."""
    id: UUID
    workspace_id: UUID
    user_id: UUID
    created_at: datetime
    updated_at: datetime
    message_count: int
    messages: Optional[List[MessageResponse]] = None

    model_config = ConfigDict(from_attributes=True)


class QueryRequest(BaseModel):
    """Schema for query request."""
    query: str = Field(..., min_length=1, max_length=5000)
    workspace_id: UUID
    conversation_id: Optional[UUID] = None
    stream: bool = False
    top_k: Optional[int] = Field(default=5, ge=1, le=20)


class QuerySource(BaseModel):
    """Schema for query source."""
    document_id: UUID
    document_name: str
    chunk_id: str
    page_number: Optional[int] = None
    text: str
    score: float


class QueryResponse(BaseModel):
    """Schema for query response."""
    answer: str
    sources: List[QuerySource]
    conversation_id: UUID
    message_id: UUID
    tokens_used: int
    latency_ms: int
