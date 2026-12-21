from typing import Annotated
from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from app.infrastructure.db import get_session
from app.agent.models import ActorContext
from app.agent.runtime import AgentRuntime
from app.skills.loader import SkillLoader
from app.skills.retriever import SkillRetriever
from app.tools.repository import ToolRepository
from app.tools.executor import ToolExecutor
from app.tools.policy import ToolPolicy

router=APIRouter(prefix="/api/v1/agent",tags=["agent"])
class ChatRequest(BaseModel):
    message: str=Field(min_length=1,max_length=12000)
class ChatResponse(BaseModel):
    task_id: str
    status: str
    message: str
    selected_skill: dict | None=None
    candidates: list[dict]=Field(default_factory=list)

@router.post("/chat",response_model=ChatResponse)
async def chat(payload: ChatRequest, session: Annotated[AsyncSession,Depends(get_session)],
               x_tenant_id: Annotated[str,Header()], x_dealership_id: Annotated[str,Header()],
               x_user_id: Annotated[str,Header()], x_permissions: Annotated[str,Header()] = ""):
    # These identity headers are for local development only; production must replace them
    # with values injected by a verified authentication middleware.
    actor=ActorContext(tenant_id=x_tenant_id,dealership_id=x_dealership_id,user_id=x_user_id,
                       permissions={p.strip() for p in x_permissions.split(",") if p.strip()})
    policy=ToolPolicy()
    runtime=AgentRuntime(SkillRetriever(session),SkillLoader(__import__("app.skills.repository",fromlist=["SkillRepository"]).SkillRepository(session)),
                         ToolExecutor(ToolRepository(session),policy),policy)
    return await runtime.run(payload.message,actor)
