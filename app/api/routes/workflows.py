from datetime import datetime
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import Principal, require_principal
from app.infrastructure.db import get_session
from app.workflow.durable import DurableWorkflowRepository
from app.workflow.repository import WorkflowRepository

router = APIRouter(prefix="/api/v1/workflows", tags=["workflows"])


class CreateWorkflow(BaseModel):
    workflow_type: str = Field(min_length=2, max_length=100)
    data: dict[str, Any] = Field(default_factory=dict)


class TransitionWorkflow(BaseModel):
    target_status: str
    expected_version: int = Field(ge=1)
    state_data: dict[str, Any] | None = None


class CreateStep(BaseModel):
    step_key: str = Field(min_length=2, max_length=160)
    sequence_no: int = Field(ge=1)
    input_data: dict[str, Any] = Field(default_factory=dict)
    side_effect: bool = False
    idempotency_key: str | None = Field(default=None, max_length=200)
    compensation_tool_key: str | None = Field(default=None, max_length=160)
    max_attempts: int = Field(default=3, ge=1, le=10)


class CreateHumanTask(BaseModel):
    task_type: str = Field(min_length=2, max_length=40)
    title: str = Field(min_length=2, max_length=300)
    instructions: str | None = None
    assigned_role: str | None = None
    assigned_user_id: UUID | None = None
    request_data: dict[str, Any] = Field(default_factory=dict)
    due_at: datetime | None = None
    waiting_status: str = "WAITING_APPROVAL"


class ResolveHumanTask(BaseModel):
    decision: str
    comment: str | None = None
    decision_data: dict[str, Any] = Field(default_factory=dict)


class CreateCheckpoint(BaseModel):
    current_step_key: str | None = None
    state_data: dict[str, Any] = Field(default_factory=dict)


class BeginCompensation(BaseModel):
    failure_reason: dict[str, Any] = Field(default_factory=dict)


@router.post("", status_code=201)
async def create(payload: CreateWorkflow,
                 session: Annotated[AsyncSession, Depends(get_session)],
                 principal: Annotated[Principal, Depends(require_principal)]):
    try:
        return await WorkflowRepository(session).create(principal, payload.workflow_type, payload.data)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@router.get("/{workflow_id}")
async def get_workflow(workflow_id: UUID,
                       session: Annotated[AsyncSession, Depends(get_session)],
                       principal: Annotated[Principal, Depends(require_principal)]):
    item = await WorkflowRepository(session).get(principal, str(workflow_id))
    if item is None:
        raise HTTPException(status_code=404, detail="Workflow not found")
    return item


@router.post("/{workflow_id}/transition")
async def transition(workflow_id: UUID, payload: TransitionWorkflow,
                     session: Annotated[AsyncSession, Depends(get_session)],
                     principal: Annotated[Principal, Depends(require_principal)]):
    try:
        result = await WorkflowRepository(session).transition(
            principal, str(workflow_id), payload.target_status,
            payload.expected_version, payload.state_data,
        )
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if result is None:
        raise HTTPException(status_code=404, detail="Workflow not found")
    return result


@router.post("/{workflow_id}/steps", status_code=201)
async def create_step(workflow_id: UUID, payload: CreateStep,
                      session: Annotated[AsyncSession, Depends(get_session)],
                      principal: Annotated[Principal, Depends(require_principal)]):
    try:
        return await DurableWorkflowRepository(session).create_step(
            principal, str(workflow_id), step_key=payload.step_key,
            sequence_no=payload.sequence_no, input_data=payload.input_data,
            side_effect=payload.side_effect, idempotency_key=payload.idempotency_key,
            compensation_tool_key=payload.compensation_tool_key,
            max_attempts=payload.max_attempts,
        )
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/{workflow_id}/checkpoints", status_code=201)
async def checkpoint(workflow_id: UUID, payload: CreateCheckpoint,
                     session: Annotated[AsyncSession, Depends(get_session)],
                     principal: Annotated[Principal, Depends(require_principal)]):
    try:
        return await DurableWorkflowRepository(session).save_checkpoint(
            principal, str(workflow_id), current_step_key=payload.current_step_key,
            state_data=payload.state_data,
        )
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/{workflow_id}/human-tasks", status_code=201)
async def create_human_task(workflow_id: UUID, payload: CreateHumanTask,
                            session: Annotated[AsyncSession, Depends(get_session)],
                            principal: Annotated[Principal, Depends(require_principal)]):
    try:
        return await DurableWorkflowRepository(session).create_human_task(
            principal, str(workflow_id), task_type=payload.task_type, title=payload.title,
            instructions=payload.instructions, assigned_role=payload.assigned_role,
            assigned_user_id=str(payload.assigned_user_id) if payload.assigned_user_id else None,
            request_data=payload.request_data, due_at=payload.due_at,
            waiting_status=payload.waiting_status,
        )
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/human-tasks/{human_task_id}/resolve")
async def resolve_human_task(human_task_id: UUID, payload: ResolveHumanTask,
                             session: Annotated[AsyncSession, Depends(get_session)],
                             principal: Annotated[Principal, Depends(require_principal)]):
    try:
        return await DurableWorkflowRepository(session).resolve_human_task(
            principal, str(human_task_id), decision=payload.decision,
            comment=payload.comment, decision_data=payload.decision_data,
        )
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/{workflow_id}/compensate")
async def begin_compensation(workflow_id: UUID, payload: BeginCompensation,
                             session: Annotated[AsyncSession, Depends(get_session)],
                             principal: Annotated[Principal, Depends(require_principal)]):
    try:
        return await DurableWorkflowRepository(session).begin_compensation(
            principal, str(workflow_id), payload.failure_reason,
        )
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
