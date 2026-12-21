from __future__ import annotations
from typing import Any
from app.tools.repository import ToolRepository
from app.tools.models import ToolCallRequest, ToolCallResult
from app.agent.models import ActorContext
from app.tools.policy import ToolPolicy

class ToolExecutor:
    """Fail-closed executor. No arbitrary endpoint invocation or shell execution."""
    def __init__(self, repository: ToolRepository, policy: ToolPolicy):
        self.repository, self.policy = repository, policy

    async def execute(self, request: ToolCallRequest, actor: ActorContext) -> ToolCallResult:
        tool = await self.repository.get(request.tool_key)
        if tool is None: return ToolCallResult(success=False, error_code="TOOL_NOT_FOUND", message="Tool is not published or its MCP server is disabled")
        try: self.policy.authorize(actor, tool)
        except PermissionError as exc: return ToolCallResult(success=False, error_code="FORBIDDEN", message=str(exc))
        # Network transport is deliberately adapter-driven; an unconfigured MCP adapter fails closed.
        return ToolCallResult(success=False, error_code="MCP_ADAPTER_NOT_CONFIGURED",
                              message="Tool metadata is registered, but no trusted MCP transport adapter is configured.")
