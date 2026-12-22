from __future__ import annotations
import json
from uuid import uuid4
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.security import Principal

class AgentTaskRepository:
    def __init__(self,session: AsyncSession):
        self.session=session

    async def create(self,principal: Principal,message: str,session_id: str|None=None) -> str:
        task_id=uuid4()
        await self.session.execute(text("""
          INSERT INTO agent.agent_task(task_id,session_id,tenant_id,dealership_id,user_id,user_message,status)
          VALUES(:id,CAST(:session AS uuid),CAST(:tenant AS uuid),CAST(:dealer AS uuid),
            CAST(:user AS uuid),:message,'RECEIVED')
        """),{"id":task_id,"session":session_id,"tenant":principal.tenant_id,
             "dealer":principal.dealership_id,"user":principal.user_id,"message":message})
        await self.session.commit()
        return str(task_id)

    async def update_status(self,task_id: str,status: str,state: dict|None=None) -> None:
        await self.session.execute(text("""
          UPDATE agent.agent_task SET status=:status,task_state=CAST(:state AS jsonb),updated_at=now()
          WHERE task_id=CAST(:id AS uuid)
        """),{"id":task_id,"status":status,"state":json.dumps(state or {})})
        await self.session.commit()

    async def record_tool(self,task_id: str,principal: Principal,tool_key: str,
                          request: dict,response: dict,status: str) -> None:
        await self.session.execute(text("""
          INSERT INTO agent.tool_execution(execution_id,task_id,tool_key,tenant_id,
            dealership_id,user_id,status,request_data,response_data,finished_at)
          VALUES(:id,CAST(:task AS uuid),:tool,CAST(:tenant AS uuid),CAST(:dealer AS uuid),
            CAST(:user AS uuid),:status,CAST(:request AS jsonb),CAST(:response AS jsonb),now())
        """),{"id":uuid4(),"task":task_id,"tool":tool_key,"tenant":principal.tenant_id,
             "dealer":principal.dealership_id,"user":principal.user_id,"status":status,
             "request":json.dumps(request,ensure_ascii=False),
             "response":json.dumps(response,ensure_ascii=False)})
        await self.session.execute(text("""
          INSERT INTO audit.agent_event(tenant_id,dealership_id,user_id,task_id,event_type,event_data)
          VALUES(CAST(:tenant AS uuid),CAST(:dealer AS uuid),CAST(:user AS uuid),
            CAST(:task AS uuid),'TOOL_EXECUTED',CAST(:data AS jsonb))
        """),{"tenant":principal.tenant_id,"dealer":principal.dealership_id,
             "user":principal.user_id,"task":task_id,
             "data":json.dumps({"tool_key":tool_key,"status":status},ensure_ascii=False)})
        await self.session.commit()
