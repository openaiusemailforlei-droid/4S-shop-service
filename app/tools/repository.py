from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

class ToolRepository:
    def __init__(self, session: AsyncSession): self.session = session
    async def get(self, tool_key: str) -> dict | None:
        result = await self.session.execute(text("""
          SELECT t.tool_id::text, t.tool_key, t.name, t.description, t.input_schema,
                 t.output_schema, t.risk_level, t.side_effect, t.status, s.server_key,
                 s.endpoint, s.transport, s.status AS server_status
          FROM registry.tool_definition t JOIN registry.mcp_server s ON s.server_id=t.server_id
          WHERE t.tool_key=:key AND t.status='PUBLISHED' AND s.status='ENABLED'
        """), {"key":tool_key})
        row=result.mappings().first()
        return dict(row) if row else None
