"""Query and conversation endpoints."""
from uuid import UUID, uuid4
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.conversation import Conversation, Message
from app.models.workspace import WorkspaceMember
from app.schemas.conversation import (
    QueryRequest,
    QueryResponse,
    ConversationResponse,
    ConversationCreate,
)
from app.services import get_rag_service

router = APIRouter()


@router.post("/", response_model=QueryResponse)
async def query(
    request: QueryRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Execute a RAG query."""
    # Check workspace access
    result = await db.execute(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == request.workspace_id,
            WorkspaceMember.user_id == current_user.id
        )
    )
    member = result.scalar_one_or_none()

    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No access to this workspace"
        )

    # Get or create conversation
    conversation = None
    conversation_history = []

    if request.conversation_id:
        # Get existing conversation
        result = await db.execute(
            select(Conversation).where(Conversation.id == request.conversation_id)
        )
        conversation = result.scalar_one_or_none()

        if not conversation or conversation.workspace_id != request.workspace_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found"
            )

        # Get conversation history
        history_result = await db.execute(
            select(Message)
            .where(Message.conversation_id == conversation.id)
            .order_by(Message.created_at)
            .limit(10)  # Last 10 messages
        )
        messages = history_result.scalars().all()
        conversation_history = [
            {"role": msg.role, "content": msg.content}
            for msg in messages
        ]

    else:
        # Create new conversation
        conversation = Conversation(
            id=uuid4(),
            workspace_id=request.workspace_id,
            user_id=current_user.id,
            title=request.query[:50] + "..." if len(request.query) > 50 else request.query,
        )
        db.add(conversation)
        await db.flush()

    # Execute RAG query
    rag_service = get_rag_service()
    try:
        result = await rag_service.query(
            query=request.query,
            workspace_id=request.workspace_id,
            conversation_history=conversation_history,
            document_ids=request.document_ids,
            top_k=request.top_k or 5,
            score_threshold=request.score_threshold or 0.7,
            stream=False,
        )

        # Save user message
        user_message = Message(
            id=uuid4(),
            conversation_id=conversation.id,
            role="user",
            content=request.query,
        )
        db.add(user_message)

        # Save assistant message
        assistant_message = Message(
            id=uuid4(),
            conversation_id=conversation.id,
            role="assistant",
            content=result["answer"],
            sources=result.get("sources", []),
        )
        db.add(assistant_message)

        # Update conversation message count
        conversation.message_count += 2
        conversation.updated_at = datetime.utcnow()

        await db.commit()

        return QueryResponse(
            answer=result["answer"],
            sources=result.get("sources", []),
            conversation_id=conversation.id,
            chunk_count=result.get("chunk_count", 0),
        )

    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Query failed: {str(e)}"
        )


@router.post("/conversations", response_model=ConversationResponse, status_code=status.HTTP_201_CREATED)
async def create_conversation(
    conversation_in: ConversationCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a new conversation."""
    # Check workspace access
    result = await db.execute(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == conversation_in.workspace_id,
            WorkspaceMember.user_id == current_user.id
        )
    )
    member = result.scalar_one_or_none()

    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No access to this workspace"
        )

    # Create conversation
    conversation = Conversation(
        workspace_id=conversation_in.workspace_id,
        user_id=current_user.id,
        title=conversation_in.title,
    )

    db.add(conversation)
    await db.commit()
    await db.refresh(conversation)

    return conversation


@router.get("/conversations", response_model=list[ConversationResponse])
async def list_conversations(
    workspace_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List conversations in a workspace."""
    # Check workspace access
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

    # Get conversations
    result = await db.execute(
        select(Conversation)
        .where(
            Conversation.workspace_id == workspace_id,
            Conversation.user_id == current_user.id
        )
        .order_by(desc(Conversation.updated_at))
    )
    conversations = result.scalars().all()

    return conversations


@router.get("/conversations/{conversation_id}", response_model=ConversationResponse)
async def get_conversation(
    conversation_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get conversation with message history."""
    result = await db.execute(
        select(Conversation)
        .where(
            Conversation.id == conversation_id,
            Conversation.user_id == current_user.id
        )
    )
    conversation = result.scalar_one_or_none()

    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found"
        )

    # Load messages
    messages_result = await db.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at)
    )
    messages = messages_result.scalars().all()

    # Attach messages to response
    conversation_dict = conversation.__dict__.copy()
    conversation_dict['messages'] = messages

    return conversation_dict


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_conversation(
    conversation_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Delete a conversation and all its messages."""
    result = await db.execute(
        select(Conversation)
        .where(
            Conversation.id == conversation_id,
            Conversation.user_id == current_user.id
        )
    )
    conversation = result.scalar_one_or_none()

    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found"
        )

    await db.delete(conversation)
    await db.commit()
