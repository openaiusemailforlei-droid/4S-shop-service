from __future__ import annotations
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

class SkillRetriever:
    """Permission-filtered PostgreSQL FTS and substring retrieval."""
    def __init__(self,session: AsyncSession):
        self.session=session

    async def search(self,query: str,domain: str|None=None,
                     permissions: set[str]|None=None,limit: int=8) -> list[dict]:
        result=await self.session.execute(text("""
          WITH q AS (SELECT plainto_tsquery('simple',:query) AS tsq),
          ranked AS (
            SELECT d.skill_key,d.domain,d.name,d.description,d.keywords,
                   d.required_permissions,d.risk_level,d.current_version,
                   ts_rank(to_tsvector('simple',coalesce(d.name,'') || ' ' ||
                     coalesce(d.description,'') || ' ' || array_to_string(d.keywords,' ')),q.tsq)
                     AS fts_score,
                   CASE WHEN d.skill_key ILIKE '%' || :query || '%' THEN 1.0
                        WHEN d.name ILIKE '%' || :query || '%' THEN 0.8
                        WHEN d.description ILIKE '%' || :query || '%' THEN 0.5
                        ELSE 0.0 END AS lexical_score
            FROM registry.skill_definition d CROSS JOIN q
            WHERE d.status='PUBLISHED'
              AND (:domain IS NULL OR d.domain=:domain)
              AND d.required_permissions <@ CAST(:permissions AS text[])
          )
          SELECT skill_key,domain,name,description,keywords,risk_level,current_version,
                 fts_score+lexical_score AS score
          FROM ranked
          WHERE fts_score>0 OR lexical_score>0
          ORDER BY score DESC,skill_key LIMIT :limit
        """),{"query":query,"domain":domain,"permissions":list(permissions or set()),
             "limit":max(1,min(limit,30))})
        return [dict(row) for row in result.mappings().all()]
