from __future__ import annotations
from typing import Any, Literal
from pydantic import BaseModel, Field

class ActorContext(BaseModel):
    tenant_id: str
    dealership_id: str
    user_id: str
    permissions: set[str] = Field(default_factory=set)
    roles: set[str] = Field(default_factory=set)

class TaskStep(BaseModel):
    step_id: str
    description: str
    skill_key: str | None = None
    status: Literal["PENDING","READY","RUNNING","SUCCEEDED","FAILED","WAITING_USER_INPUT","WAITING_CONFIRMATION"] = "PENDING"
    depends_on: list[str] = Field(default_factory=list)
    input: dict[str, Any] = Field(default_factory=dict)
    result: dict[str, Any] | None = None

class AgentTask(BaseModel):
    task_id: str
    user_message: str
    actor: ActorContext
    steps: list[TaskStep] = Field(default_factory=list)
    context: dict[str, Any] = Field(default_factory=dict)
    status: str = "PLANNING"
