from __future__ import annotations

from dataclasses import dataclass
from typing import Any


def estimate_tokens(value: str) -> int:
    """Conservative, dependency-free estimate for mixed Chinese/English text."""
    if not value:
        return 0
    ascii_chars = sum(1 for char in value if ord(char) < 128)
    non_ascii_chars = len(value) - ascii_chars
    return max(1, (ascii_chars + 3) // 4 + non_ascii_chars)


def _truncate_to_tokens(value: str, token_limit: int) -> str:
    if token_limit <= 0:
        return ""
    low, high = 0, len(value)
    while low < high:
        middle = (low + high + 1) // 2
        if estimate_tokens(value[:middle]) <= token_limit:
            low = middle
        else:
            high = middle - 1
    return value[:low]


@dataclass(frozen=True)
class ContextSelection:
    messages: list[dict[str, Any]]
    summary: str | None
    estimated_tokens: int
    omitted_messages: int


class ConversationContextBuilder:
    """Select a contiguous tail of recent messages plus a bounded summary."""

    def __init__(self, max_tokens: int = 12000, summary_reserve: int = 2000):
        if max_tokens < 512:
            raise ValueError("max_tokens must be at least 512")
        self.max_tokens = max_tokens
        self.summary_reserve = min(max(0, summary_reserve), max_tokens // 2)

    def build(
        self,
        recent_messages: list[dict[str, Any]],
        summary: str | None = None,
    ) -> ContextSelection:
        summary_text = summary.strip() if summary else None
        summary_text = _truncate_to_tokens(summary_text, self.summary_reserve) if summary_text else None
        summary_tokens = estimate_tokens(summary_text or "")
        available = self.max_tokens - summary_tokens
        selected: list[dict[str, Any]] = []
        used = 0
        omitted = 0
        for message in reversed(recent_messages):
            content = str(message.get("content") or "")
            cost = estimate_tokens(content) + 8
            if used + cost > available:
                omitted = len(recent_messages) - len(selected)
                break
            selected.append({"role": message["role"], "content": content})
            used += cost
        selected.reverse()
        return ContextSelection(
            messages=selected,
            summary=summary_text,
            estimated_tokens=used + summary_tokens,
            omitted_messages=omitted,
        )
