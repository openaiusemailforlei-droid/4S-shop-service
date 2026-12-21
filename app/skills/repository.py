import json
from typing import Any
from uuid import uuid4

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


class SkillRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create_skill(self, payload: dict[str, Any]) -> dict[str, Any]:
        skill_id = uuid4()
        version_id = uuid4()
        async with self.session.begin():
            await self.session.execute(
                text("""
                    INSERT INTO registry.skill_definition
                    (skill_id, skill_key, domain, name, description, status,
                     current_version, keywords, examples, required_permissions, risk_level)
                    VALUES (CAST(:skill_id AS uuid), :skill_key, :domain, :name, :description,
                            'DRAFT', 1, :keywords, CAST(:examples AS jsonb),
                            :required_permissions, :risk_level)
                """),
                {**payload, "skill_id": str(skill_id), "examples": json.dumps(payload["examples"])},
            )
            await self.session.execute(
                text("""
                    INSERT INTO registry.skill_version
                    (skill_version_id, skill_id, version, definition_uri, input_schema,
                     output_schema, definition_content, changelog, status)
                    VALUES (CAST(:version_id AS uuid), CAST(:skill_id AS uuid), 1,
                            :definition_uri, CAST(:input_schema AS jsonb),
                            CAST(:output_schema AS jsonb), :definition_content, :changelog, 'DRAFT')
                """),
                {
                    "version_id": str(version_id), "skill_id": str(skill_id),
                    "definition_uri": f"db://registry/skills/{payload['skill_key']}/versions/1",
                    "input_schema": json.dumps(payload["input_schema"]),
                    "output_schema": json.dumps(payload["output_schema"]),
                    "definition_content": payload["definition_content"],
                    "changelog": payload["changelog"],
                },
            )
        return {"skill_id": str(skill_id), "skill_key": payload["skill_key"], "version": 1}

    async def list_published(self, domain: str | None, keyword: str | None,
                             limit: int, offset: int) -> list[dict[str, Any]]:
        result = await self.session.execute(text("""
            SELECT skill_id::text AS skill_id, skill_key, domain, name, description,
                   status, current_version, keywords, risk_level
            FROM registry.skill_definition
            WHERE status = 'PUBLISHED'
              AND (:domain IS NULL OR domain = :domain)
              AND (:keyword IS NULL OR skill_key ILIKE '%' || :keyword || '%'
                   OR name ILIKE '%' || :keyword || '%'
                   OR description ILIKE '%' || :keyword || '%'
                   OR :keyword = ANY(keywords))
            ORDER BY domain, skill_key LIMIT :limit OFFSET :offset
        """), {"domain": domain, "keyword": keyword, "limit": limit, "offset": offset})
        return [dict(row) for row in result.mappings().all()]

    async def get_published(self, skill_key: str) -> dict[str, Any] | None:
        result = await self.session.execute(text("""
            SELECT d.skill_id::text AS skill_id, d.skill_key, d.domain, d.name,
                   d.description, d.status, d.current_version, d.keywords, d.risk_level,
                   v.input_schema, v.output_schema, v.definition_content, v.version
            FROM registry.skill_definition d
            JOIN registry.skill_version v
              ON v.skill_id = d.skill_id AND v.version = d.current_version
            WHERE d.skill_key = :skill_key AND d.status = 'PUBLISHED'
              AND v.status = 'PUBLISHED'
        """), {"skill_key": skill_key})
        row = result.mappings().first()
        if row is None:
            return None
        data = dict(row)
        deps = await self.session.execute(text("""
            SELECT target.skill_key AS depends_on_skill_key, dep.required, dep.min_version
            FROM registry.skill_dependency dep
            JOIN registry.skill_definition target ON target.skill_id = dep.depends_on_skill_id
            WHERE dep.skill_id = CAST(:skill_id AS uuid) ORDER BY target.skill_key
        """), {"skill_id": data["skill_id"]})
        data["dependencies"] = [dict(item) for item in deps.mappings().all()]
        return data

    async def create_version(
        self, skill_key: str, payload: dict[str, Any]
    ) -> dict[str, Any] | None:
        async with self.session.begin():
            skill = await self.session.execute(text("""
                SELECT skill_id FROM registry.skill_definition
                WHERE skill_key = :skill_key FOR UPDATE
            """), {"skill_key": skill_key})
            skill_row = skill.mappings().first()
            if skill_row is None:
                return None
            version_result = await self.session.execute(text("""
                SELECT COALESCE(MAX(version), 0) + 1 AS next_version
                FROM registry.skill_version WHERE skill_id = :skill_id
            """), {"skill_id": skill_row["skill_id"]})
            version = int(version_result.scalar_one())
            await self.session.execute(text("""
                INSERT INTO registry.skill_version
                (skill_version_id, skill_id, version, definition_uri, input_schema,
                 output_schema, definition_content, changelog, status)
                VALUES (CAST(:version_id AS uuid), :skill_id, :version, :definition_uri,
                        CAST(:input_schema AS jsonb), CAST(:output_schema AS jsonb),
                        :definition_content, :changelog, 'DRAFT')
            """), {
                "version_id": str(uuid4()), "skill_id": skill_row["skill_id"],
                "version": version,
                "definition_uri": f"db://registry/skills/{skill_key}/versions/{version}",
                "input_schema": json.dumps(payload["input_schema"]),
                "output_schema": json.dumps(payload["output_schema"]),
                "definition_content": payload["definition_content"],
                "changelog": payload["changelog"],
            })
        return {"skill_key": skill_key, "version": version, "status": "DRAFT"}

    async def publish(self, skill_key: str, version: int) -> bool:
        async with self.session.begin():
            result = await self.session.execute(text("""
                SELECT skill_id FROM registry.skill_definition
                WHERE skill_key = :skill_key FOR UPDATE
            """), {"skill_key": skill_key})
            skill = result.mappings().first()
            if skill is None:
                return False
            version_result = await self.session.execute(text("""
                SELECT skill_version_id FROM registry.skill_version
                WHERE skill_id = :skill_id AND version = :version
            """), {"skill_id": skill["skill_id"], "version": version})
            if version_result.first() is None:
                return False
            await self.session.execute(text("""
                UPDATE registry.skill_version SET status = 'DEPRECATED'
                WHERE skill_id = :skill_id AND status = 'PUBLISHED'
            """), {"skill_id": skill["skill_id"]})
            await self.session.execute(text("""
                UPDATE registry.skill_version SET status = 'PUBLISHED'
                WHERE skill_id = :skill_id AND version = :version
            """), {"skill_id": skill["skill_id"], "version": version})
            await self.session.execute(text("""
                UPDATE registry.skill_definition
                SET status = 'PUBLISHED', current_version = :version, updated_at = now()
                WHERE skill_id = :skill_id
            """), {"skill_id": skill["skill_id"], "version": version})
        return True

    async def replace_dependencies(self, skill_key: str,
                                   dependencies: list[dict[str, Any]]) -> bool:
        async with self.session.begin():
            await self.session.execute(text("SELECT pg_advisory_xact_lock(742091)"))
            result = await self.session.execute(text(
                "SELECT skill_id FROM registry.skill_definition WHERE skill_key=:key FOR UPDATE"
            ), {"key": skill_key})
            source = result.mappings().first()
            if source is None:
                return False
            source_id = source["skill_id"]
            target_keys = [item["depends_on_skill_key"] for item in dependencies]
            if skill_key in target_keys or len(target_keys) != len(set(target_keys)):
                raise ValueError("Self dependency or duplicate dependency is not allowed")
            targets = await self.session.execute(text("""
                SELECT skill_id, skill_key FROM registry.skill_definition
                WHERE skill_key = ANY(CAST(:keys AS text[]))
            """), {"keys": target_keys})
            target_by_key = {row["skill_key"]: row["skill_id"] for row in targets.mappings().all()}
            if len(target_by_key) != len(target_keys):
                raise ValueError("One or more dependency Skills do not exist")
            for target_id in target_by_key.values():
                if source_id in await self._reachable_from(target_id):
                    raise ValueError("Dependency would create a cycle")
            await self.session.execute(text(
                "DELETE FROM registry.skill_dependency WHERE skill_id = :source_id"
            ), {"source_id": source_id})
            for item in dependencies:
                await self.session.execute(text("""
                    INSERT INTO registry.skill_dependency
                    (skill_id, depends_on_skill_id, required, min_version)
                    VALUES (:source_id, :target_id, :required, :min_version)
                """), {
                    "source_id": source_id,
                    "target_id": target_by_key[item["depends_on_skill_key"]],
                    "required": item["required"], "min_version": item["min_version"],
                })
        return True

    async def _reachable_from(self, start_id: Any) -> set[Any]:
        result = await self.session.execute(text("""
            WITH RECURSIVE walk(node_id) AS (
                SELECT depends_on_skill_id FROM registry.skill_dependency WHERE skill_id = :start
                UNION
                SELECT dep.depends_on_skill_id
                FROM registry.skill_dependency dep JOIN walk ON dep.skill_id = walk.node_id
            ) SELECT node_id FROM walk
        """), {"start": start_id})
        return {row[0] for row in result.all()}
