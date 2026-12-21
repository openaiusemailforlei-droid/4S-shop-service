from app.agent.models import ActorContext

class ToolPolicy:
    def authorize(self, actor: ActorContext, tool: dict) -> None:
        required = set(tool.get("required_permissions") or [])
        if not required.issubset(actor.permissions):
            raise PermissionError("Required permission is missing")
        if tool.get("side_effect") and tool.get("risk_level","R0") in {"R2","R3","R4"}:
            raise PermissionError("This operation requires an explicit confirmation workflow")
