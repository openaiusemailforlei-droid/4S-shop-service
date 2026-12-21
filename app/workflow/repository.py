from uuid import uuid4
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.security import Principal
from app.workflow.state import WorkflowEngine

class WorkflowRepository:
    def __init__(self,session: AsyncSession):
        self.session=session

    async def create(self,principal: Principal,workflow_type: str,data: dict):
        if "workflow.create" not in principal.permissions:
            raise PermissionError("workflow.create permission is required")
        workflow_id=uuid4()
        await self.session.execute(text("""
          INSERT INTO workflow.business_workflow
          (workflow_id,workflow_type,tenant_id,dealership_id,user_id,status,state_data)
          VALUES(:id,:type,CAST(:tenant AS uuid),CAST(:dealer AS uuid),CAST(:user AS uuid),
                 'PENDING',CAST(:data AS jsonb))
        """),{"id":workflow_id,"type":workflow_type,"tenant":principal.tenant_id,
             "dealer":principal.dealership_id,"user":principal.user_id,
             "data":__import__("json").dumps(data)})
        await self.session.commit()
        return {"workflow_id":str(workflow_id),"status":"PENDING","version":1}

    async def get(self,principal: Principal,workflow_id: str):
        result=await self.session.execute(text("""
          SELECT workflow_id::text,workflow_type,status,current_step,state_data,version,
                 created_at,updated_at
          FROM workflow.business_workflow
          WHERE workflow_id=CAST(:id AS uuid) AND tenant_id=CAST(:tenant AS uuid)
            AND dealership_id=CAST(:dealer AS uuid)
            AND (user_id=CAST(:user AS uuid) OR :can_view_all=TRUE)
        """),{"id":workflow_id,"tenant":principal.tenant_id,"dealer":principal.dealership_id,
             "user":principal.user_id,"can_view_all":"workflow.read.all" in principal.permissions})
        row=result.mappings().first()
        return dict(row) if row else None

    async def transition(self,principal: Principal,workflow_id: str,target: str,
                         expected_version: int,state_data: dict|None=None):
        if "workflow.manage" not in principal.permissions:
            raise PermissionError("workflow.manage permission is required")
        current=await self.get(principal,workflow_id)
        if current is None:
            return None
        WorkflowEngine.validate_transition(current["status"],target)
        result=await self.session.execute(text("""
          UPDATE workflow.business_workflow
          SET status=:target,state_data=COALESCE(CAST(:data AS jsonb),state_data),
              version=version+1,updated_at=now()
          WHERE workflow_id=CAST(:id AS uuid) AND version=:version
          RETURNING workflow_id::text,status,version
        """),{"target":target,"data":__import__("json").dumps(state_data) if state_data is not None else None,
             "id":workflow_id,"version":expected_version})
        row=result.mappings().first()
        if row is None:
            await self.session.rollback()
            raise RuntimeError("Workflow version conflict; reload the latest state")
        await self.session.commit()
        return dict(row)
