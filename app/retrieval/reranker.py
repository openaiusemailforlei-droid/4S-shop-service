from __future__ import annotations

import logging
import math
from typing import Any, Protocol

import httpx

logger = logging.getLogger(__name__)


class RerankerProvider(Protocol):
    async def rerank(
        self, query: str, documents: list[str], top_n: int
    ) -> list[dict[str, float | int]]: ...


class CohereCompatibleReranker:
    """Adapter for Cohere v2 and compatible POST /rerank APIs."""

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.cohere.com/v2",
        model: str = "rerank-v3.5",
        timeout: int = 20,
    ) -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout

    async def rerank(
        self, query: str, documents: list[str], top_n: int
    ) -> list[dict[str, float | int]]:
        if not self.api_key:
            raise RuntimeError("Reranker API key is not configured")
        if not documents:
            return []
        bounded_top_n = max(1, min(top_n, len(documents)))
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.base_url}/rerank",
                json={
                    "model": self.model,
                    "query": query,
                    "documents": documents,
                    "top_n": bounded_top_n,
                },
                headers={"Authorization": f"Bearer {self.api_key}"},
            )
            response.raise_for_status()
            payload: dict[str, Any] = response.json()

        raw_results = payload.get("results")
        if not isinstance(raw_results, list):
            raise ValueError("Reranker response must contain a results array")

        results: list[dict[str, float | int]] = []
        seen: set[int] = set()
        for item in raw_results:
            if not isinstance(item, dict):
                raise ValueError("Reranker result item must be an object")
            index = item.get("index")
            score = item.get("relevance_score")
            if isinstance(index, bool) or not isinstance(index, int):
                raise ValueError("Reranker result index must be an integer")
            if index < 0 or index >= len(documents) or index in seen:
                raise ValueError("Reranker returned an invalid or duplicate index")
            if isinstance(score, bool) or not isinstance(score, (int, float)):
                raise ValueError("Reranker relevance_score must be numeric")
            if not math.isfinite(float(score)):
                raise ValueError("Reranker relevance_score must be finite")
            seen.add(index)
            results.append({"index": index, "score": float(score)})
        return sorted(results, key=lambda item: float(item["score"]), reverse=True)


def build_reranker(settings: Any) -> RerankerProvider | None:
    """Build an optional reranker from settings; no key means RRF-only mode."""
    api_key = getattr(settings, "reranker_api_key", "")
    if not api_key:
        return None
    return CohereCompatibleReranker(
        api_key=api_key,
        base_url=getattr(settings, "reranker_base_url", "https://api.cohere.com/v2"),
        model=getattr(settings, "reranker_model", "rerank-v3.5"),
    )


async def rerank_candidates(
    query: str,
    candidates: list[dict[str, Any]],
    provider: RerankerProvider | None,
    text_builder,
    limit: int,
) -> list[dict[str, Any]]:
    """Rerank a candidate pool and safely fall back to its RRF order on failure."""
    if not candidates:
        return []
    if provider is None:
        return candidates[:limit]

    documents = [text_builder(item) for item in candidates]
    try:
        ranked = await provider.rerank(query, documents, min(limit, len(documents)))
        by_index = {int(item["index"]): float(item["score"]) for item in ranked}
        if not by_index:
            return candidates[:limit]
        output = []
        for index, candidate in enumerate(candidates):
            if index in by_index:
                enriched = dict(candidate)
                enriched["rerank_score"] = by_index[index]
                output.append(enriched)
        output.sort(key=lambda item: float(item["rerank_score"]), reverse=True)
        return output[:limit]
    except Exception:
        logger.warning("Reranker failed; falling back to RRF order", exc_info=True)
        return candidates[:limit]
