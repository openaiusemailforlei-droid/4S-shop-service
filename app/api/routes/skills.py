import secrets
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.infrastructure.db import get_session
from app.skills.embeddings import OpenAICompatibleEmbeddingProvider, SkillEmbeddingIndexer
from app.skills.repository import SkillRepository
from app.skills.schemas import SkillCreate, SkillDependencyUpdate, SkillVersionCreate
from app.skills.service import SkillService

router = APIRouter(prefix="/api/v1/skills", tags=["skills"])


async def get_skill_service(
    session: Annotated[AsyncSession, Depends(get_session)]
) -> SkillService:
    return SkillService(SkillRepository(session))


async def require_registry_admin(
    x_registry_admin_token: Annotated[str | None, Header()] = None,
) -> None:
    expected = get_settings().registry_admin_token
    if not expected or not x_registry_admin_token or not secrets.compare_digest(
        expected, x_registry_admin_token
    ):
        raise HTTPException(status_code=403, detail="Registry administrator access required")


Service = Annotated[SkillService, Depends(get_skill_service)]


@router.get("")
async def list_skills(
    service: Service,
    domain: str | None = None,
    keyword: str | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> dict[str, object]:
    items = await service.list_published(domain, keyword, limit, offset)
    return {"items": items, "limit": limit, "offset": offset}


@router.get("/{skill_key}")
async def get_skill(skill_key: str, service: Service) -> dict[str, object]:
    skill = await service.get_published(skill_key)
    if skill is None:
        raise HTTPException(status_code=404, detail="Skill not found")
    return skill


@router.post("", status_code=201, dependencies=[Depends(require_registry_admin)])
async def create_skill(payload: SkillCreate, service: Service) -> dict[str, object]:
    try:
        return await service.create(payload.model_dump())
    except Exception as exc:
        if "unique" in str(exc).lower():
            raise HTTPException(status_code=409, detail="Skill key already exists") from exc
        raise


@router.post(
    "/{skill_key}/versions",
    status_code=201,
    dependencies=[Depends(require_registry_admin)],
)
async def create_skill_version(
    skill_key: str, payload: SkillVersionCreate, service: Service
) -> dict[str, object]:
    result = await service.create_version(skill_key, payload.model_dump())
    if result is None:
        raise HTTPException(status_code=404, detail="Skill not found")
    return result


@router.post("/{skill_key}/publish", dependencies=[Depends(require_registry_admin)])
async def publish_skill(
    skill_key: str,
    service: Service,
    version: int = Query(ge=1),
) -> dict[str, object]:
    published = await service.publish(skill_key, version)
    if not published:
        raise HTTPException(status_code=404, detail="Skill or version not found")
    return {"skill_key": skill_key, "version": version, "status": "PUBLISHED"}


@router.put("/{skill_key}/dependencies", dependencies=[Depends(require_registry_admin)])
async def update_dependencies(
    skill_key: str, payload: SkillDependencyUpdate, service: Service
) -> dict[str, object]:
    try:
        updated = await service.replace_dependencies(
            skill_key, [item.model_dump() for item in payload.dependencies]
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(status_code=404, detail="Skill not found")
    return {"skill_key": skill_key, "dependency_count": len(payload.dependencies)}


@router.post("/embeddings/reindex", dependencies=[Depends(require_registry_admin)])
async def reindex_skill_embeddings(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> dict[str, int]:
    settings = get_settings()
    if not settings.embedding_api_key:
        raise HTTPException(
            status_code=503,
            detail="Embedding API is not configured; set EMBEDDING_API_KEY first",
        )
    provider = OpenAICompatibleEmbeddingProvider(
        settings.embedding_api_key,
        settings.embedding_base_url,
        settings.embedding_model,
        settings.embedding_dimensions,
    )
    try:
        return await SkillEmbeddingIndexer(session, provider).index_pending()
    except Exception:
        await session.rollback()
        raise
