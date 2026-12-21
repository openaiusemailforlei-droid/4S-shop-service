from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

class ToolRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get(self, tool_key: str) -> dict | None:
        result = await self.session.execute(text("""
          SELECT t.tool_id::text AS tool_id, t.tool_key, t.name, t.description,
                 t.input_schema, t.output_schema, t.required_permissions,
                 t.risk_level, t.side_effect, t.timeout_seconds, t.status,
                 s.server_key, s.endpoint, s.transport, s.status AS server_status
          FROM registry.tool_definition t
          JOIN registry.mcp_server s ON s.server_id=t.server_id
          WHERE t.tool_key=:key
        """), {"key": tool_key})
        row = result.mappings().first()
        return dict(row) if row else None

    async def list_for_skill(self, skill_key: str) -> list[dict]:
        result = await self.session.execute(text("""
          SELECT t.tool_key, t.name, t.description, t.input_schema, t.output_schema,
                 t.required_permissions, t.risk_level, t.side_effect, t.timeout_seconds,
                 t.status, s.server_key, s.endpoint, s.transport, s.status AS server_status
          FROM registry.skill_definition d
          JOIN registry.skill_tool_mapping m ON m.skill_id=d.skill_id
          JOIN registry.tool_definition t ON t.tool_id=m.tool_id
          JOIN registry.mcp_server s ON s.server_id=t.server_id
          WHERE d.skill_key=:key AND d.status='PUBLISHED'
            AND t.status='PUBLISHED' AND s.status='ENABLED'
          ORDER BY t.tool_key
        """), {"key": skill_key})
        return [dict(row) for row in result.mappings().all()]
