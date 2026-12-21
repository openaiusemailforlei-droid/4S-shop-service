from typing import Any
from pydantic import BaseModel, Field

class JsonRpcRequest(BaseModel):
    jsonrpc: str = "2.0"
    id: str | int
    method: str
    params: dict[str, Any] = Field(default_factory=dict)

class JsonRpcError(BaseModel):
    code: int
    message: str
    data: Any | None = None

class JsonRpcResponse(BaseModel):
    jsonrpc: str = "2.0"
    id: str | int | None
    result: dict[str, Any] | None = None
    error: JsonRpcError | None = None
