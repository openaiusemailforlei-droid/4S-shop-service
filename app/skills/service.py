from typing import Any

from app.skills.repository import SkillRepository


class SkillService:
    def __init__(self, repository: SkillRepository) -> None:
        self.repository = repository

    async def create(self, payload: dict[str, Any]) -> dict[str, Any]:
        return await self.repository.create_skill(payload)

    async def list_published(self, domain: str | None, keyword: str | None,
                             limit: int, offset: int) -> list[dict[str, Any]]:
        return await self.repository.list_published(domain, keyword, limit, offset)

    async def get_published(self, skill_key: str) -> dict[str, Any] | None:
        return await self.repository.get_published(skill_key)

    async def create_version(self, skill_key: str,
                             payload: dict[str, Any]) -> dict[str, Any] | None:
        return await self.repository.create_version(skill_key, payload)

    async def publish(self, skill_key: str, version: int) -> bool:
        return await self.repository.publish(skill_key, version)

    async def replace_dependencies(self, skill_key: str,
                                   dependencies: list[dict[str, Any]]) -> bool:
        return await self.repository.replace_dependencies(skill_key, dependencies)
