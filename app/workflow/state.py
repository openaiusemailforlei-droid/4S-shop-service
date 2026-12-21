from enum import StrEnum
from pydantic import BaseModel, Field

class WorkflowStatus(StrEnum):
    PENDING="PENDING"; RUNNING="RUNNING"; WAITING_CONFIRMATION="WAITING_CONFIRMATION"
    SUCCEEDED="SUCCEEDED"; FAILED="FAILED"; CANCELLED="CANCELLED"

class WorkflowState(BaseModel):
    workflow_id: str
    workflow_type: str
    tenant_id: str
    dealership_id: str
    user_id: str
    status: WorkflowStatus = WorkflowStatus.PENDING
    current_step: str | None = None
    data: dict = Field(default_factory=dict)
    version: int = 1
