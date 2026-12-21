from typing import Any
from pydantic import BaseModel, Field

class ToolCallRequest(BaseModel):
    tool_key: str
    arguments: dict[str, Any] = Field(default_factory=dict)
    idempotency_key: str | None = None

class ToolCallResult(BaseModel):
    success: bool
    data: dict[str, Any] = Field(default_factory=dict)
    error_code: str | None = None
    message: str | None = None
    retryable: bool = False
