from typing import Annotated,Any
from uuid import UUID
from fastapi import APIRouter,Depends,HTTPException
from pydantic import BaseModel,Field
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.security import Principal,require_principal
from app.infrastructure.db import get_session
from app.workflow.repository import WorkflowRepository

router=APIRouter(prefix="/api/v1/workflows",tags=["workflows"])
class CreateWorkflow(BaseModel):
    workflow_type: str=Field(min_length=2,max_length=100)
    data: dict[str,Any]=Field(default_factory=dict)
class TransitionWorkflow(BaseModel):
    target_status: str
    expected_version: int=Field(ge=1)
    state_data: dict[str,Any]|None=None

@router.post("",status_code=201)
async def create(payload: CreateWorkflow,session: Annotated[AsyncSession,Depends(get_session)],
                 principal: Annotated[Principal,Depends(require_principal)]):
    try:
        return await WorkflowRepository(session).create(principal,payload.workflow_type,payload.data)
    except PermissionError as exc:
        raise HTTPException(status_code=403,detail=str(exc)) from exc

@router.get("/{workflow_id}")
async def get_workflow(workflow_id: UUID,session: Annotated[AsyncSession,Depends(get_session)],
                       principal: Annotated[Principal,Depends(require_principal)]):
    item=await WorkflowRepository(session).get(principal,str(workflow_id))
    if item is None:
        raise HTTPException(status_code=404,detail="Workflow not found")
    return item

@router.post("/{workflow_id}/transition")
async def transition(workflow_id: UUID,payload: TransitionWorkflow,
                      session: Annotated[AsyncSession,Depends(get_session)],
                      principal: Annotated[Principal,Depends(require_principal)]):
    try:
        result=await WorkflowRepository(session).transition(principal,str(workflow_id),
            payload.target_status,payload.expected_version,payload.state_data)
    except PermissionError as exc:
        raise HTTPException(status_code=403,detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422,detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=409,detail=str(exc)) from exc
    if result is None:
        raise HTTPException(status_code=404,detail="Workflow not found")
    return result
