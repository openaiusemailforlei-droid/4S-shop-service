from __future__ import annotations

import math
from collections.abc import Iterable, Mapping, Sequence
from typing import Any


def _unique_in_order(values: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    result = []
    for value in values:
        if value not in seen:
            seen.add(value)
            result.append(value)
    return result


def evaluate_query(
    retrieved_ids: Sequence[str],
    relevant_ids: Iterable[str],
    k_values: Sequence[int] = (1, 3, 5, 10),
) -> dict[str, float]:
    """Calculate binary Recall@K, MRR@K and NDCG@K for one query."""
    relevant = set(relevant_ids)
    if not relevant:
        raise ValueError("Each evaluation query must have at least one relevant id")
    if any(k <= 0 for k in k_values):
        raise ValueError("All K values must be positive")

    ranked = _unique_in_order(retrieved_ids)
    metrics: dict[str, float] = {}
    for k in k_values:
        top = ranked[:k]
        hits = [1 if item in relevant else 0 for item in top]
        recall = sum(hits) / len(relevant)
        reciprocal_rank = next(
            (1.0 / rank for rank, hit in enumerate(hits, start=1) if hit), 0.0
        )
        dcg = sum(hit / math.log2(rank + 1) for rank, hit in enumerate(hits, start=1))
        ideal_hits = min(len(relevant), k)
        idcg = sum(1.0 / math.log2(rank + 1) for rank in range(1, ideal_hits + 1))
        metrics[f"recall_at_{k}"] = recall
        metrics[f"mrr_at_{k}"] = reciprocal_rank
        metrics[f"ndcg_at_{k}"] = dcg / idcg if idcg else 0.0
    return metrics


def evaluate_dataset(
    cases: Sequence[Mapping[str, Any]],
    k_values: Sequence[int] = (1, 3, 5, 10),
) -> dict[str, Any]:
    """Macro-average query metrics. Each case needs retrieved_ids and relevant_ids."""
    if not cases:
        raise ValueError("Evaluation dataset must contain at least one query")
    per_query = [
        evaluate_query(
            case.get("retrieved_ids", []),
            case.get("relevant_ids", []),
            k_values,
        )
        for case in cases
    ]
    keys = list(per_query[0])
    averages = {
        key: sum(item[key] for item in per_query) / len(per_query) for key in keys
    }
    return {"query_count": len(per_query), "metrics": averages, "per_query": per_query}
