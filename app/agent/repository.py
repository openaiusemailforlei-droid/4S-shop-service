from __future__ import annotations

import json
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import Principal
from app.infrastructure.sql.registry import sql_registry


class AgentTaskRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(
        self, principal: Principal, message: str, session_id: str | None = None
    ) -> str:
        task_id = uuid4()
        await self.session.execute(
            sql_registry.get("agent.task.create"),
            {
                "id": task_id,
                "session": session_id,
                "tenant": principal.tenant_id,
                "dealer": principal.dealership_id,
                "user": principal.user_id,
                "message": message,
            },
        )
        await self.session.commit()
        return str(task_id)

    async def update_status(
        self, task_id: str, status: str, state: dict | None = None
    ) -> None:
        await self.session.execute(
            sql_registry.get("agent.task.update_status"),
            {"id": task_id, "status": status, "state": json.dumps(state or {})},
        )
        await self.session.commit()

    async def record_tool(
        self,
        task_id: str,
        principal: Principal,
        tool_key: str,
        request: dict,
        response: dict,
        status: str,
    ) -> None:
        await self.session.execute(
            sql_registry.get("agent.tool_execution.create"),
            {
                "id": uuid4(),
                "task": task_id,
                "tool": tool_key,
                "tenant": principal.tenant_id,
                "dealer": principal.dealership_id,
                "user": principal.user_id,
                "status": status,
                "request": json.dumps(request, ensure_ascii=False),
                "response": json.dumps(response, ensure_ascii=False),
            },
        )
        await self.session.execute(
            sql_registry.get("audit.agent_tool_executed"),
            {
                "tenant": principal.tenant_id,
                "dealer": principal.dealership_id,
                "user": principal.user_id,
                "task": task_id,
                "data": json.dumps(
                    {"tool_key": tool_key, "status": status}, ensure_ascii=False
                ),
            },
        )
        await self.session.commit()
