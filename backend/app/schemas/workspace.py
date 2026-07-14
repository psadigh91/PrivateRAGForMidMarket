"""Workspace schemas."""
from datetime import datetime
from typing import Optional
from uuid import UUID
from pydantic import BaseModel, Field, ConfigDict
from decimal import Decimal


class WorkspaceBase(BaseModel):
    """Base workspace schema."""
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None


class WorkspaceCreate(WorkspaceBase):
    """Schema for creating a workspace."""
    storage_quota_gb: Optional[int] = Field(default=10, ge=1, le=1000)


class WorkspaceUpdate(BaseModel):
    """Schema for updating a workspace."""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    storage_quota_gb: Optional[int] = Field(None, ge=1, le=1000)


class WorkspaceResponse(WorkspaceBase):
    """Schema for workspace response."""
    id: UUID
    owner_id: UUID
    created_at: datetime
    updated_at: datetime
    storage_quota_gb: int
    storage_used_gb: Decimal

    model_config = ConfigDict(from_attributes=True)


class WorkspaceMemberCreate(BaseModel):
    """Schema for adding a member to a workspace."""
    user_id: UUID
    role: str = Field(..., pattern="^(admin|editor|viewer)$")


class WorkspaceMemberUpdate(BaseModel):
    """Schema for updating workspace member."""
    role: str = Field(..., pattern="^(admin|editor|viewer)$")


class WorkspaceMemberResponse(BaseModel):
    """Schema for workspace member response."""
    id: UUID
    workspace_id: UUID
    user_id: UUID
    role: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
