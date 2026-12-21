from app.core.security import Principal

class PolicyDenied(PermissionError):
    pass

class ToolPolicy:
    def authorize(self,principal: Principal,tool: dict) -> None:
        required=set(tool.get("required_permissions") or [])
        if not required.issubset(principal.permissions):
            raise PolicyDenied("Required permission is missing")
        if tool.get("status")!="PUBLISHED" or tool.get("server_status")!="ENABLED":
            raise PolicyDenied("Tool or MCP server is not enabled")
        if tool.get("side_effect"):
            raise PolicyDenied(
                "Write operations are disabled until durable idempotency, approval and confirmation "
                "execution are configured for this business operation."
            )
