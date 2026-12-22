from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.conversation.repository import ConversationRepository
from app.core.security import Principal, require_principal
from app.infrastructure.db import get_session

router = APIRouter(prefix="/api/v1/conversations", tags=["conversations"])


class CreateConversation(BaseModel):
    title: str | None = Field(default=None, max_length=300)


@router.post("", status_code=201)
async def create_conversation(
    payload: CreateConversation,
    session: Annotated[AsyncSession, Depends(get_session)],
    principal: Annotated[Principal, Depends(require_principal)],
):
    session_id = await ConversationRepository(session).create(principal, payload.title)
    return {"conversation_id": session_id, "status": "ACTIVE"}


@router.get("/{conversation_id}")
async def get_conversation(
    conversation_id: UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    principal: Annotated[Principal, Depends(require_principal)],
):
    repository = ConversationRepository(session)
    conversation = await repository.get_owned(principal, str(conversation_id))
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    messages = await repository.recent_messages(principal, str(conversation_id), limit=100)
    return {"conversation": conversation, "messages": messages}


@router.get("/artifacts/{artifact_id}")
async def get_artifact(
    artifact_id: UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    principal: Annotated[Principal, Depends(require_principal)],
):
    artifact = await ConversationRepository(session).read_text_artifact(principal, str(artifact_id))
    if artifact is None:
        raise HTTPException(status_code=404, detail="Artifact not found")
    return artifact
