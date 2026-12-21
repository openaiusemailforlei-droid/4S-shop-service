from __future__ import annotations

from typing import Any, Protocol

import httpx


class EmbeddingProvider(Protocol):
    async def embed(self, texts: list[str]) -> list[list[float]]: ...


class OpenAICompatibleEmbeddingProvider:
    """OpenAI-compatible embeddings API adapter."""

    def __init__(
        self,
        api_key: str,
        base_url: str,
        model: str = "text-embedding-3-small",
        dimensions: int = 1536,
        timeout: int = 30,
    ) -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.dimensions = dimensions
        self.timeout = timeout

    async def embed(self, texts: list[str]) -> list[list[float]]:
        if not self.api_key:
            raise RuntimeError("Embedding API key is not configured")
        if not texts:
            return []
        payload: dict[str, Any] = {"model": self.model, "input": texts}
        if self.dimensions:
            payload["dimensions"] = self.dimensions
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.base_url}/embeddings",
                json=payload,
                headers={"Authorization": f"Bearer {self.api_key}"},
            )
            response.raise_for_status()
            data = response.json()
        rows = sorted(data.get("data", []), key=lambda item: item.get("index", 0))
        vectors = [row.get("embedding") for row in rows]
        if len(vectors) != len(texts):
            raise ValueError("Embedding response count does not match input count")
        for vector in vectors:
            if not isinstance(vector, list) or len(vector) != self.dimensions:
                raise ValueError(
                    f"Embedding dimension mismatch; expected {self.dimensions}"
                )
            if any(not isinstance(value, (int, float)) for value in vector):
                raise ValueError("Embedding response contains non-numeric values")
        return [[float(value) for value in vector] for vector in vectors]


class SkillEmbeddingIndexer:
    """Backfills vectors for published Skills; safe to invoke repeatedly."""

    def __init__(self, session: Any, provider: EmbeddingProvider, batch_size: int = 64):
        self.session = session
        self.provider = provider
        self.batch_size = max(1, min(batch_size, 128))

    async def index_pending(self) -> dict[str, int]:
        from sqlalchemy import text

        result = await self.session.execute(
            text("""
                SELECT skill_key, name, description, keywords
                FROM registry.skill_definition
                WHERE status = 'PUBLISHED' AND embedding IS NULL
                ORDER BY skill_key
                LIMIT :limit
            """),
            {"limit": self.batch_size},
        )
        rows = [dict(row) for row in result.mappings().all()]
        if not rows:
            return {"indexed": 0, "remaining": 0}

        texts = [
            "Skill: " + row["name"] + "\nDomain capability: " + row["description"]
            + "\nKeywords: " + " ".join(row.get("keywords") or [])
            for row in rows
        ]
        vectors = await self.provider.embed(texts)
        for row, vector in zip(rows, vectors, strict=True):
            vector_literal = "[" + ",".join(f"{value:.10f}" for value in vector) + "]"
            await self.session.execute(
                text("""
                    UPDATE registry.skill_definition
                    SET embedding = CAST(:embedding AS vector), updated_at = now()
                    WHERE skill_key = :skill_key AND status = 'PUBLISHED'
                """),
                {"embedding": vector_literal, "skill_key": row["skill_key"]},
            )
        await self.session.commit()

        remaining_result = await self.session.execute(
            text("""
                SELECT count(*) FROM registry.skill_definition
                WHERE status = 'PUBLISHED' AND embedding IS NULL
            """)
        )
        return {"indexed": len(rows), "remaining": int(remaining_result.scalar_one())}
