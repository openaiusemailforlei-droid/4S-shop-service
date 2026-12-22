from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.provider import OpenAICompatibleProvider
from app.agent.repository import AgentTaskRepository
from app.agent.runtime import AgentRuntime
from app.conversation.context import ConversationContextBuilder
from app.conversation.repository import ConversationRepository
from app.core.config import get_settings
from app.core.security import Principal, require_principal
from app.infrastructure.db import get_session
from app.knowledge.service import KnowledgeService
from app.skills.embeddings import OpenAICompatibleEmbeddingProvider
from app.skills.loader import SkillLoader
from app.skills.repository import SkillRepository
from app.skills.retriever import SkillRetriever
from app.tools.executor import ToolExecutor
from app.tools.policy import ToolPolicy
from app.tools.repository import ToolRepository
from app.retrieval.reranker import build_reranker

router = APIRouter(prefix="/api/v1/agent", tags=["agent"])


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=12000)
    conversation_id: UUID | None = None


@router.post("/chat")
async def chat(
    payload: ChatRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    principal: Annotated[Principal, Depends(require_principal)],
):
    settings = get_settings()
    conversations = ConversationRepository(session)
    conversation_id = (
        str(payload.conversation_id)
        if payload.conversation_id
        else await conversations.create(principal)
    )
    if await conversations.get_owned(principal, conversation_id) is None:
        raise HTTPException(status_code=404, detail="Conversation not found")

    history = await conversations.recent_messages(principal, conversation_id, limit=100)
    summary = await conversations.get_summary(principal, conversation_id)
    context = ConversationContextBuilder(
        max_tokens=settings.conversation_context_max_tokens,
        summary_reserve=settings.conversation_summary_reserve_tokens,
    ).build(history, summary)
    turn_id = str(uuid4())
    await conversations.append_message(
        principal, conversation_id, "user", payload.message, turn_id=turn_id
    )
    await conversations.save_context_snapshot(
        principal,
        conversation_id,
        {
            "summary": context.summary,
            "messages": context.messages + [{"role": "user", "content": payload.message}],
            "omitted_messages": context.omitted_messages,
        },
        context.estimated_tokens,
    )

    provider = OpenAICompatibleProvider(
        settings.llm_api_key, settings.llm_base_url, settings.llm_model
    )
    embedding_provider = None
    if settings.embedding_api_key:
        embedding_provider = OpenAICompatibleEmbeddingProvider(
            settings.embedding_api_key, settings.embedding_base_url,
            settings.embedding_model, settings.embedding_dimensions,
        )
    reranker = build_reranker(settings)
    skills = SkillRepository(session)
    tools = ToolRepository(session)
    runtime = AgentRuntime(
        SkillRetriever(session, embedding_provider, reranker=reranker),
        SkillLoader(skills), tools, ToolExecutor(tools, ToolPolicy()), provider,
        KnowledgeService(session, embedding_provider, reranker=reranker),
        AgentTaskRepository(session), settings.max_tool_calls,
    )
    result = await runtime.run(
        payload.message, principal, session_id=conversation_id,
        history_messages=context.messages, conversation_summary=context.summary,
    )
    if result.get("message"):
        await conversations.append_message(
            principal, conversation_id, "assistant", str(result["message"]), turn_id=turn_id,
            metadata={"task_id": result.get("task_id"), "status": result.get("status")},
        )
    result["conversation_id"] = conversation_id
    result["context"] = {
        "estimated_tokens": context.estimated_tokens,
        "omitted_messages": context.omitted_messages,
        "summary_included": bool(context.summary),
    }
    return result
