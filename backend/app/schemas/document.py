"""Document schemas."""
from datetime import datetime
from typing import Optional, Dict, Any
from uuid import UUID
from pydantic import BaseModel, Field, ConfigDict


class DocumentBase(BaseModel):
    """Base document schema."""
    filename: str
    mime_type: str


class DocumentCreate(DocumentBase):
    """Schema for document creation."""
    workspace_id: UUID
    file_size: int


class DocumentResponse(DocumentBase):
    """Schema for document response."""
    id: UUID
    workspace_id: UUID
    uploaded_by: Optional[UUID]
    file_size: int
    s3_key: str
    status: str
    chunk_count: int
    page_count: Optional[int]
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime]
    metadata: Optional[Dict[str, Any]]
    embedding_model: Optional[str]

    model_config = ConfigDict(from_attributes=True)


class DocumentList(BaseModel):
    """Schema for paginated document list."""
    items: list[DocumentResponse]
    total: int
    page: int
    page_size: int
    has_more: bool


class DocumentUploadResponse(BaseModel):
    """Schema for document upload response with presigned URL."""
    document_id: UUID
    upload_url: str
    fields: Dict[str, str]
    expires_in: int
