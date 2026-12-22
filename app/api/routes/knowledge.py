from datetime import datetime
from typing import Annotated, Any, Literal
import secrets

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.security import Principal, require_principal
from app.infrastructure.db import get_session
from app.knowledge.service import KnowledgeService
from app.skills.embeddings import OpenAICompatibleEmbeddingProvider
from app.retrieval.reranker import build_reranker

router = APIRouter(prefix="/api/v1/knowledge", tags=["knowledge"])


class IngestRequest(BaseModel):
    domain: str = Field(min_length=1, max_length=80)
    title: str = Field(min_length=1, max_length=500)
    content: str = Field(min_length=1, max_length=2_000_000)
    metadata: dict[str, Any] = Field(default_factory=dict)
    source_name: str | None = Field(default=None, max_length=1000)
    source_type: str = Field(default="UNKNOWN", min_length=1, max_length=40)
    authority: str | None = Field(default=None, max_length=120)
    owner: str | None = Field(default=None, max_length=160)
    source_uri: str | None = Field(default=None, max_length=2000)
    trust_level: Literal["AUTHORITATIVE", "VERIFIED", "UNVERIFIED", "UNTRUSTED"] = "UNVERIFIED"
    verified_at: datetime | None = None
    valid_from: datetime | None = None
    valid_to: datetime | None = None
    version_no: int = Field(default=1, ge=1)
    supersedes_document_id: str | None = None


class LifecycleRequest(BaseModel):
    lifecycle_status: Literal["PUBLISHED", "REVOKED", "EXPIRED"]


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=4000)
    domain: str | None = Field(default=None, max_length=80)
    limit: int = Field(default=8, ge=1, le=30)


def get_embedding_provider():
    settings = get_settings()
    if not settings.embedding_api_key:
        return None
    return OpenAICompatibleEmbeddingProvider(
        settings.embedding_api_key,
        settings.embedding_base_url,
        settings.embedding_model,
        settings.embedding_dimensions,
    )


def get_knowledge_service(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> KnowledgeService:
    return KnowledgeService(
        session,
        get_embedding_provider(),
        reranker=build_reranker(get_settings()),
    )


async def require_registry_admin(
    x_registry_admin_token: Annotated[str | None, Header()] = None,
) -> None:
    expected = get_settings().registry_admin_token
    if not expected or not x_registry_admin_token or not secrets.compare_digest(
        expected, x_registry_admin_token
    ):
        raise HTTPException(status_code=403, detail="Registry administrator access required")


Service = Annotated[KnowledgeService, Depends(get_knowledge_service)]


@router.post("/documents", status_code=201)
async def ingest(
    payload: IngestRequest,
    service: Service,
    principal: Annotated[Principal, Depends(require_principal)],
):
    if "knowledge.write" not in principal.permissions:
        raise HTTPException(status_code=403, detail="knowledge.write permission is required")
    return await service.ingest_text(
        principal.tenant_id,
        payload.domain,
        payload.title,
        payload.content,
        payload.metadata,
        payload.source_name,
        payload.source_type,
        payload.authority,
        payload.owner,
        payload.source_uri,
        payload.trust_level,
        payload.verified_at,
        payload.valid_from,
        payload.valid_to,
        payload.version_no,
        "REVIEW",
        payload.supersedes_document_id,
    )


@router.patch(
    "/documents/{document_id}/lifecycle",
    dependencies=[Depends(require_registry_admin)],
)
async def update_document_lifecycle(
    document_id: str,
    payload: LifecycleRequest,
    service: Service,
    principal: Annotated[Principal, Depends(require_principal)],
):
    updated = await service.publish_document(
        principal.tenant_id,
        document_id,
        payload.lifecycle_status,
        changed_by=principal.user_id,
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Document not found or lifecycle transition rejected")
    return {"document_id": document_id, "lifecycle_status": payload.lifecycle_status}


@router.post("/search")
async def search(
    payload: SearchRequest,
    service: Service,
    principal: Annotated[Principal, Depends(require_principal)],
):
    if "knowledge.read" not in principal.permissions:
        raise HTTPException(status_code=403, detail="knowledge.read permission is required")
    items = await service.search(
        principal.tenant_id, payload.query, payload.domain, payload.limit
    )
    return {
        "status": "FOUND" if items else "NOT_FOUND",
        "retrieval_mode": (
            ("HYBRID_RERANKED" if service.embedding_provider else "FTS_RERANKED")
            if items and items[0].get("rerank_score") is not None
            else ("HYBRID" if service.embedding_provider else "FTS")
        ),
        "reranker_configured": service.reranker is not None,
        "items": items,
    }


@router.post("/embeddings/reindex", dependencies=[Depends(require_registry_admin)])
async def reindex_embeddings(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> dict[str, int]:
    provider = get_embedding_provider()
    if provider is None:
        raise HTTPException(
            status_code=503,
            detail="Embedding API is not configured; set EMBEDDING_API_KEY first",
        )
    try:
        return await KnowledgeService(session, provider).reindex_pending()
    except Exception:
        await session.rollback()
        raise
