"""Document management endpoints."""
from uuid import UUID, uuid4
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.document import Document, DocumentStatus
from app.models.workspace import WorkspaceMember
from app.schemas.document import DocumentResponse, DocumentList, DocumentUploadResponse
from app.services import get_s3_service

router = APIRouter()


@router.post("/", response_model=DocumentUploadResponse, status_code=status.HTTP_201_CREATED)
async def create_document_upload_url(
    workspace_id: UUID,
    filename: str,
    mime_type: str,
    file_size: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a document record and return a presigned S3 upload URL."""
    # Check if user has access to workspace
    result = await db.execute(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == current_user.id
        )
    )
    member = result.scalar_one_or_none()

    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No access to this workspace"
        )

    # Validate file size
    from app.core.config import settings
    max_size = settings.MAX_FILE_SIZE_MB * 1024 * 1024
    if file_size > max_size:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File size exceeds maximum allowed size of {settings.MAX_FILE_SIZE_MB}MB"
        )

    # Validate MIME type
    if mime_type not in settings.ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"File type {mime_type} is not supported"
        )

    # Create document record
    document = Document(
        id=uuid4(),
        workspace_id=workspace_id,
        uploaded_by=current_user.id,
        filename=filename,
        file_size=file_size,
        mime_type=mime_type,
        s3_key="",  # Will be set after presigned URL generation
        status=DocumentStatus.UPLOADING,
    )
    db.add(document)
    await db.flush()  # Get the document ID

    # Generate presigned S3 upload URL
    s3_service = get_s3_service()
    try:
        presigned_data = s3_service.generate_upload_presigned_url(
            document_id=document.id,
            filename=filename,
            mime_type=mime_type,
        )

        # Update document with S3 key
        document.s3_key = presigned_data["s3_key"]
        await db.commit()
        await db.refresh(document)

        return DocumentUploadResponse(
            document_id=document.id,
            upload_url=presigned_data["url"],
            upload_fields=presigned_data["fields"],
            s3_key=presigned_data["s3_key"],
        )

    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate upload URL: {str(e)}"
        )


@router.get("/", response_model=DocumentList)
async def list_documents(
    workspace_id: UUID,
    page: int = 1,
    page_size: int = 50,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List documents in a workspace."""
    # Check access
    result = await db.execute(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == current_user.id
        )
    )
    member = result.scalar_one_or_none()

    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No access to this workspace"
        )

    # Get documents
    offset = (page - 1) * page_size
    result = await db.execute(
        select(Document)
        .where(
            Document.workspace_id == workspace_id,
            Document.deleted_at.is_(None)
        )
        .order_by(desc(Document.created_at))
        .offset(offset)
        .limit(page_size + 1)  # Get one extra to check if there are more
    )
    documents = result.scalars().all()

    has_more = len(documents) > page_size
    if has_more:
        documents = documents[:page_size]

    # Get total count
    count_result = await db.execute(
        select(Document)
        .where(
            Document.workspace_id == workspace_id,
            Document.deleted_at.is_(None)
        )
    )
    total = len(count_result.scalars().all())

    return DocumentList(
        items=documents,
        total=total,
        page=page,
        page_size=page_size,
        has_more=has_more,
    )


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get document by ID."""
    result = await db.execute(
        select(Document)
        .join(WorkspaceMember)
        .where(
            Document.id == document_id,
            WorkspaceMember.user_id == current_user.id,
            Document.deleted_at.is_(None)
        )
    )
    document = result.scalar_one_or_none()

    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )

    return document


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    document_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Soft delete a document."""
    result = await db.execute(
        select(Document)
        .join(WorkspaceMember)
        .where(
            Document.id == document_id,
            WorkspaceMember.user_id == current_user.id,
            Document.deleted_at.is_(None)
        )
    )
    document = result.scalar_one_or_none()

    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )

    # Soft delete
    document.deleted_at = datetime.utcnow()
    await db.commit()

    # Note: Actual S3 deletion can be done async via Celery task
    # For now, we just mark as deleted in DB


@router.get("/{document_id}/download")
async def download_document(
    document_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get presigned download URL for document."""
    result = await db.execute(
        select(Document)
        .join(WorkspaceMember)
        .where(
            Document.id == document_id,
            WorkspaceMember.user_id == current_user.id,
            Document.deleted_at.is_(None)
        )
    )
    document = result.scalar_one_or_none()

    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )

    # Generate presigned S3 download URL
    s3_service = get_s3_service()
    try:
        download_url = s3_service.generate_download_presigned_url(
            s3_key=document.s3_key
        )
        return {"download_url": download_url, "filename": document.filename}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate download URL: {str(e)}"
        )
