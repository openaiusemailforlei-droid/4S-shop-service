from __future__ import annotations
from dataclasses import dataclass
from fastapi import Header, HTTPException, Request
from app.core.config import get_settings

@dataclass(frozen=True)
class Principal:
    tenant_id: str
    dealership_id: str
    user_id: str
    permissions: frozenset[str]
    roles: frozenset[str] = frozenset()

async def require_principal(
    request: Request,
    x_tenant_id: str | None = Header(default=None),
    x_dealership_id: str | None = Header(default=None),
    x_user_id: str | None = Header(default=None),
    x_permissions: str = Header(default=""),
    x_roles: str = Header(default=""),
) -> Principal:
    principal = getattr(request.state, "principal", None)
    if principal is not None:
        return principal
    settings = get_settings()
    if settings.app_env == "local" and settings.allow_dev_identity_headers:
        if not all((x_tenant_id, x_dealership_id, x_user_id)):
            raise HTTPException(status_code=401, detail="Authenticated actor context is required")
        return Principal(
            x_tenant_id, x_dealership_id, x_user_id,
            frozenset(p.strip() for p in x_permissions.split(",") if p.strip()),
            frozenset(role.strip() for role in x_roles.split(",") if role.strip()),
        )
    raise HTTPException(status_code=401, detail="No trusted authentication provider is configured")
