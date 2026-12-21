from __future__ import annotations
import httpx
from jsonschema import ValidationError,validate
from app.core.security import Principal
from app.mcp.client import MCPError,MCPHttpClient
from app.tools.models import ToolCallRequest,ToolCallResult
from app.tools.policy import ToolPolicy
from app.tools.repository import ToolRepository

class ToolExecutor:
    def __init__(self,repository: ToolRepository,policy: ToolPolicy,
                 mcp_client: MCPHttpClient|None=None):
        self.repository,self.policy=repository,policy
        self.mcp_client=mcp_client or MCPHttpClient()

    async def execute(self,request: ToolCallRequest,principal: Principal) -> ToolCallResult:
        tool=await self.repository.get(request.tool_key)
        if tool is None:
            return ToolCallResult(success=False,error_code="TOOL_NOT_FOUND",message="Tool is not registered")
        try:
            self.policy.authorize(principal,tool)
            validate(instance=request.arguments,schema=tool["input_schema"])
        except PermissionError as exc:
            return ToolCallResult(success=False,error_code="FORBIDDEN",message=str(exc))
        except ValidationError as exc:
            return ToolCallResult(success=False,error_code="INVALID_TOOL_ARGUMENTS",message=exc.message)
        if not tool.get("endpoint") or tool.get("transport") not in {"streamable_http","http"}:
            return ToolCallResult(success=False,error_code="MCP_TRANSPORT_UNAVAILABLE",
                                  message="Registered MCP server has no supported HTTP endpoint")
        try:
            result=await self.mcp_client.call_tool(tool["endpoint"],tool["tool_key"],
                request.arguments,int(tool.get("timeout_seconds") or 30),
                metadata={"tenant_id":principal.tenant_id,"dealership_id":principal.dealership_id,
                          "user_id":principal.user_id})
            structured=result.get("structuredContent")
            if tool.get("output_schema") and structured is not None:
                validate(instance=structured,schema=tool["output_schema"])
            return ToolCallResult(success=True,data=result)
        except ValidationError as exc:
            return ToolCallResult(success=False,error_code="INVALID_TOOL_OUTPUT",message=exc.message)
        except (MCPError,httpx.HTTPError,TimeoutError) as exc:
            return ToolCallResult(success=False,error_code="MCP_EXECUTION_FAILED",
                                  message=str(exc),retryable=False)
