from __future__ import annotations

import json
from uuid import uuid4

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import Principal
from app.workflow.state import WorkflowEngine


class WorkflowRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, principal: Principal, workflow_type: str, data: dict):
        if "workflow.create" not in principal.permissions:
            raise PermissionError("workflow.create permission is required")
        workflow_id = uuid4()
        await self.session.execute(text("""
          INSERT INTO workflow.business_workflow
          (workflow_id,workflow_type,tenant_id,dealership_id,user_id,status,state_data)
          VALUES(:id,:type,CAST(:tenant AS uuid),CAST(:dealer AS uuid),CAST(:user AS uuid),
                 'PENDING',CAST(:data AS jsonb))
        """), {"id": workflow_id, "type": workflow_type, "tenant": principal.tenant_id,
               "dealer": principal.dealership_id, "user": principal.user_id,
               "data": json.dumps(data, ensure_ascii=False)})
        await self.session.execute(text("""
          INSERT INTO workflow.workflow_event(
            workflow_id,event_type,to_status,actor_user_id,event_data)
          VALUES(CAST(:id AS uuid),'WORKFLOW_CREATED','PENDING',CAST(:user AS uuid),
            CAST(:data AS jsonb))
        """), {"id": workflow_id, "user": principal.user_id,
               "data": json.dumps({"workflow_type": workflow_type}, ensure_ascii=False)})
        await self.session.commit()
        return {"workflow_id": str(workflow_id), "status": "PENDING", "version": 1}

    async def get(self, principal: Principal, workflow_id: str):
        result = await self.session.execute(text("""
          SELECT workflow_id::text,workflow_type,status,current_step,state_data,version,
                 created_at,updated_at,suspended_reason,resume_at,attempt_count,next_attempt_at,
                 last_error,cancel_requested
          FROM workflow.business_workflow
          WHERE workflow_id=CAST(:id AS uuid) AND tenant_id=CAST(:tenant AS uuid)
            AND dealership_id=CAST(:dealer AS uuid)
            AND (user_id=CAST(:user AS uuid) OR :can_view_all=TRUE)
        """), {"id": workflow_id, "tenant": principal.tenant_id,
               "dealer": principal.dealership_id, "user": principal.user_id,
               "can_view_all": "workflow.read.all" in principal.permissions})
        row = result.mappings().first()
        return dict(row) if row else None

    async def transition(self, principal: Principal, workflow_id: str, target: str,
                         expected_version: int, state_data: dict | None = None):
        if "workflow.manage" not in principal.permissions:
            raise PermissionError("workflow.manage permission is required")
        current = await self.get(principal, workflow_id)
        if current is None:
            return None
        WorkflowEngine.validate_transition(current["status"], target)
        result = await self.session.execute(text("""
          UPDATE workflow.business_workflow
          SET status=:target,state_data=COALESCE(CAST(:data AS jsonb),state_data),
              suspended_reason=CASE WHEN :is_waiting
                THEN suspended_reason ELSE NULL END,
              version=version+1,updated_at=now()
          WHERE workflow_id=CAST(:id AS uuid) AND version=:version
          RETURNING workflow_id::text,status,version
        """), {"target": target,
               "data": json.dumps(state_data, ensure_ascii=False)
               if state_data is not None else None,
               "is_waiting": target in {
                   "WAITING_USER", "WAITING_APPROVAL", "WAITING_EXTERNAL",
                   "WAITING_CONFIRMATION",
               },
               "id": workflow_id, "version": expected_version})
        row = result.mappings().first()
        if row is None:
            await self.session.rollback()
            raise RuntimeError("Workflow version conflict; reload the latest state")
        await self.session.execute(text("""
          INSERT INTO workflow.workflow_event(
            workflow_id,event_type,from_status,to_status,actor_user_id,event_data)
          VALUES(CAST(:id AS uuid),'STATUS_CHANGED',:source,:target,
            CAST(:user AS uuid),CAST(:data AS jsonb))
        """), {"id": workflow_id, "source": current["status"], "target": target,
               "user": principal.user_id,
               "data": json.dumps(state_data or {}, ensure_ascii=False)})
        await self.session.commit()
        return dict(row)
