from __future__ import annotations
from typing import Any, Protocol
import httpx

class LLMProvider(Protocol):
    async def respond(self, *, system: str, messages: list[dict[str, Any]],
                      tools: list[dict[str, Any]]) -> dict[str, Any]: ...

class OpenAICompatibleProvider:
    """OpenAI-compatible chat-completions adapter (OpenAI, DeepSeek and compatible gateways)."""
    def __init__(self, api_key: str, base_url: str, model: str, timeout: int = 60):
        self.api_key, self.base_url, self.model, self.timeout = api_key, base_url.rstrip("/"), model, timeout

    async def respond(self, *, system: str, messages: list[dict[str, Any]],
                      tools: list[dict[str, Any]]) -> dict[str, Any]:
        if not self.api_key:
            raise RuntimeError("LLM API key is not configured")
        payload_messages = [{"role":"system","content":system}, *messages]
        payload = {"model":self.model,"messages":payload_messages,"tools":tools or None,
                   "tool_choice":"auto" if tools else None}
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(self.base_url + "/chat/completions", json=payload,
                headers={"Authorization":f"Bearer {self.api_key}"})
            response.raise_for_status()
            data = response.json()
        choice = data["choices"][0]["message"]
        calls = []
        for call in choice.get("tool_calls") or []:
            import json
            calls.append({"id":call["id"],"name":call["function"]["name"],
                          "arguments":json.loads(call["function"]["arguments"])})
        return {"content":choice.get("content") or "", "tool_calls":calls,
                "finish_reason":data["choices"][0].get("finish_reason")}
