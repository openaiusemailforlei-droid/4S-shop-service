from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.provider import OpenAICompatibleProvider
from app.agent.repository import AgentTaskRepository
from app.agent.runtime import AgentRuntime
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


@router.post("/chat")
async def chat(
    payload: ChatRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    principal: Annotated[Principal, Depends(require_principal)],
):
    settings = get_settings()
    provider = OpenAICompatibleProvider(
        settings.llm_api_key, settings.llm_base_url, settings.llm_model
    )
    embedding_provider = None
    if settings.embedding_api_key:
        embedding_provider = OpenAICompatibleEmbeddingProvider(
            settings.embedding_api_key,
            settings.embedding_base_url,
            settings.embedding_model,
            settings.embedding_dimensions,
        )
    reranker = build_reranker(settings)
    skills = SkillRepository(session)
    tools = ToolRepository(session)
    policy = ToolPolicy()
    runtime = AgentRuntime(
        SkillRetriever(session, embedding_provider, reranker=reranker),
        SkillLoader(skills),
        tools,
        ToolExecutor(tools, policy),
        provider,
        KnowledgeService(session, embedding_provider, reranker=reranker),
        AgentTaskRepository(session),
        settings.max_tool_calls,
    )
    return await runtime.run(payload.message, principal)
