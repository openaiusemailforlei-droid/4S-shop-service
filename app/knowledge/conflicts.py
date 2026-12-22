from __future__ import annotations

import re
from collections import defaultdict
from typing import Any

_FACT_PATTERNS: tuple[tuple[str, re.Pattern[str], str], ...] = (
    (
        "warranty_duration_months",
        re.compile(
            r"(?:质保|保修)(?:期限|期)?\s*(?:为|是|：|:)?\s*(\d+(?:\.\d+)?)\s*(年|个月|月)"
            r"|(?:warranty)(?:\s+(?:period|term))?\s*(?:is|:)?\s*"
            r"(\d+(?:\.\d+)?)\s*(years?|months?)",
            re.IGNORECASE,
        ),
        "duration",
    ),
    (
        "maintenance_interval_km",
        re.compile(
            r"(?:保养周期|保养间隔)\s*(?:为|是|：|:)?\s*(\d+(?:\.\d+)?)\s*(公里|km)"
            r"|(?:maintenance interval)\s*(?:is|:)?\s*"
            r"(\d+(?:\.\d+)?)\s*(km|kilometers?)",
            re.IGNORECASE,
        ),
        "distance",
    ),
)


def _normalized_value(match: re.Match[str], kind: str) -> float | None:
    groups = match.groups()
    number = next((value for value in groups if value and re.fullmatch(r"\d+(?:\.\d+)?", value)), None)
    unit = next((value for value in groups if value and not re.fullmatch(r"\d+(?:\.\d+)?", value)), None)
    if number is None or unit is None:
        return None
    value = float(number)
    normalized_unit = unit.lower()
    if kind == "duration" and normalized_unit in {"年", "year", "years"}:
        return value * 12
    return value


def extract_business_facts(content: str) -> dict[str, float]:
    facts: dict[str, float] = {}
    for fact_key, pattern, kind in _FACT_PATTERNS:
        match = pattern.search(content)
        if match:
            value = _normalized_value(match, kind)
            if value is not None:
                facts[fact_key] = value
    return facts


def detect_knowledge_conflicts(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Detect explicit numeric policy disagreements across distinct documents."""
    by_fact: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for item in items:
        for fact_key, value in extract_business_facts(str(item.get("content", ""))).items():
            by_fact[fact_key].append({
                "value": value,
                "title": item.get("title"),
                "document_id": item.get("document_id"),
                "chunk_id": item.get("chunk_id"),
                "source_uri": item.get("source_uri"),
                "version_no": item.get("version_no"),
                "trust_level": item.get("trust_level"),
                "content": item.get("content", ""),
            })

    conflicts = []
    for fact_key, evidence in by_fact.items():
        distinct_documents = {entry["document_id"] for entry in evidence}
        distinct_values = {entry["value"] for entry in evidence}
        if len(distinct_documents) > 1 and len(distinct_values) > 1:
            conflicts.append({
                "fact": fact_key,
                "evidence": evidence,
                "reason": "不同有效文档对同一结构化业务事实给出了不同数值。",
            })
    return conflicts
