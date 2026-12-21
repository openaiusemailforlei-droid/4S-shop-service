from typing import Annotated,Any
from fastapi import APIRouter,Depends,HTTPException
from pydantic import BaseModel,Field
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.security import Principal,require_principal
from app.infrastructure.db import get_session
from app.knowledge.service import KnowledgeService

router=APIRouter(prefix="/api/v1/knowledge",tags=["knowledge"])
class IngestRequest(BaseModel):
    domain: str=Field(min_length=1,max_length=80)
    title: str=Field(min_length=1,max_length=500)
    content: str=Field(min_length=1,max_length=2000000)
    metadata: dict[str,Any]=Field(default_factory=dict)
    source_name: str|None=None
class SearchRequest(BaseModel):
    query: str=Field(min_length=1,max_length=4000)
    domain: str|None=None
    limit: int=Field(default=8,ge=1,le=30)

@router.post("/documents",status_code=201)
async def ingest(payload: IngestRequest,session: Annotated[AsyncSession,Depends(get_session)],
                 principal: Annotated[Principal,Depends(require_principal)]):
    if "knowledge.write" not in principal.permissions:
        raise HTTPException(status_code=403,detail="knowledge.write permission is required")
    return await KnowledgeService(session).ingest_text(principal.tenant_id,payload.domain,
        payload.title,payload.content,payload.metadata,payload.source_name)

@router.post("/search")
async def search(payload: SearchRequest,session: Annotated[AsyncSession,Depends(get_session)],
                 principal: Annotated[Principal,Depends(require_principal)]):
    if "knowledge.read" not in principal.permissions:
        raise HTTPException(status_code=403,detail="knowledge.read permission is required")
    items=await KnowledgeService(session).search(principal.tenant_id,payload.query,
                                                  payload.domain,payload.limit)
    return {"status":"FOUND" if items else "NOT_FOUND","items":items}
