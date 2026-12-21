from __future__ import annotations
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

class SkillRetriever:
    def __init__(self, session: AsyncSession): self.session = session

    async def search(self, query: str, domain: str | None = None,
                     permissions: set[str] | None = None, limit: int = 8) -> list[dict]:
        # FTS + lexical matching baseline. Vector scoring is added by migration when embeddings exist.
        result = await self.session.execute(text("""
          SELECT skill_key, domain, name, description, keywords, risk_level, current_version,
                 ts_rank(to_tsvector('simple', coalesce(name,'') || ' ' || coalesce(description,'') || ' ' ||
                   array_to_string(keywords, ' ')), plainto_tsquery('simple', :q)) AS fts_score
          FROM registry.skill_definition
          WHERE status='PUBLISHED' AND (:domain IS NULL OR domain=:domain)
            AND (cardinality(required_permissions)=0 OR required_permissions <@ CAST(:permissions AS text[]))
            AND (to_tsvector('simple', coalesce(name,'') || ' ' || coalesce(description,'') || ' ' ||
                 array_to_string(keywords, ' ')) @@ plainto_tsquery('simple', :q)
                 OR skill_key ILIKE '%' || :q || '%' OR name ILIKE '%' || :q || '%')
          ORDER BY fts_score DESC, skill_key LIMIT :lim
        """), {"q": query, "domain": domain, "permissions": list(permissions or set()), "lim": max(1,min(limit,30))})
        return [dict(x) for x in result.mappings().all()]
