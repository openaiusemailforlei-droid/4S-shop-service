from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.skills.embeddings import EmbeddingProvider
from app.retrieval.reranker import RerankerProvider, rerank_candidates


class SkillRetriever:
    """Permission-filtered hybrid Skill retrieval using FTS, vectors and RRF."""

    def __init__(
        self,
        session: AsyncSession,
        embedding_provider: EmbeddingProvider | None = None,
        reranker: RerankerProvider | None = None,
    ):
        self.session = session
        self.embedding_provider = embedding_provider
        self.reranker = reranker

    async def search(
        self,
        query: str,
        domain: str | None = None,
        permissions: set[str] | None = None,
        limit: int = 8,
    ) -> list[dict]:
        bounded_limit = max(1, min(limit, 30))
        candidate_limit = max(20, min(bounded_limit * 4, 120))
        permissions_list = sorted(permissions or set())
        embedding_literal: str | None = None

        if self.embedding_provider is not None:
            vectors = await self.embedding_provider.embed([query])
            if vectors:
                embedding_literal = "[" + ",".join(
                    f"{value:.10f}" for value in vectors[0]
                ) + "]"

        result = await self.session.execute(
            text("""
                WITH eligible AS (
                    SELECT d.skill_key, d.domain, d.name, d.description, d.keywords,
                           d.required_permissions, d.risk_level, d.current_version,
                           d.embedding
                    FROM registry.skill_definition d
                    WHERE d.status = 'PUBLISHED'
                      AND (CAST(:domain AS text) IS NULL OR d.domain = CAST(:domain AS text))
                      AND d.required_permissions <@ CAST(:permissions AS text[])
                ),
                lexical AS (
                    SELECT e.skill_key,
                           ts_rank(
                               to_tsvector('simple'::regconfig,
                                   coalesce(e.name, '') || ' ' || coalesce(e.description, '')),
                               plainto_tsquery('simple'::regconfig, :query)
                           ) AS lexical_score
                    FROM eligible e
                    WHERE to_tsvector('simple'::regconfig,
                              coalesce(e.name, '') || ' ' || coalesce(e.description, ''))
                              @@ plainto_tsquery('simple'::regconfig, :query)
                       OR e.keywords @> ARRAY[:query]::text[]
                       OR EXISTS (
                           SELECT 1 FROM unnest(e.keywords) AS kw(value)
                           WHERE kw.value ILIKE '%' || :query || '%'
                       )
                       OR e.skill_key ILIKE '%' || :query || '%'
                       OR e.name ILIKE '%' || :query || '%'
                       OR e.description ILIKE '%' || :query || '%'
                    ORDER BY lexical_score DESC, e.skill_key
                    LIMIT :candidate_limit
                ),
                dense AS (
                    SELECT e.skill_key,
                           e.embedding <=> CAST(:embedding AS vector) AS distance
                    FROM eligible e
                    WHERE CAST(:embedding AS vector) IS NOT NULL AND e.embedding IS NOT NULL
                    ORDER BY e.embedding <=> CAST(:embedding AS vector), e.skill_key
                    LIMIT :candidate_limit
                ),
                ranked AS (
                    SELECT skill_key,
                           1.0 / (60 + row_number() OVER (
                               ORDER BY lexical_score DESC, skill_key
                           )) AS rrf_score
                    FROM lexical
                    UNION ALL
                    SELECT skill_key,
                           1.0 / (60 + row_number() OVER (
                               ORDER BY distance ASC, skill_key
                           )) AS rrf_score
                    FROM dense
                ),
                fused AS (
                    SELECT skill_key, sum(rrf_score) AS score
                    FROM ranked
                    GROUP BY skill_key
                )
                SELECT e.skill_key, e.domain, e.name, e.description, e.keywords,
                       e.risk_level, e.current_version, fused.score
                FROM fused
                JOIN eligible e ON e.skill_key = fused.skill_key
                ORDER BY fused.score DESC, e.skill_key
                LIMIT :limit
            """),
            {
                "query": query,
                "domain": domain,
                "permissions": permissions_list,
                "embedding": embedding_literal,
                "candidate_limit": candidate_limit,
                "limit": candidate_limit,
            },
        )
        candidates = [dict(row) for row in result.mappings().all()]
        return await rerank_candidates(
            query,
            candidates,
            self.reranker,
            lambda item: (
                f"Skill: {item.get('name', '')}\n"
                f"Description: {item.get('description', '')}\n"
                f"Keywords: {' '.join(item.get('keywords') or [])}"
            ),
            bounded_limit,
        )
