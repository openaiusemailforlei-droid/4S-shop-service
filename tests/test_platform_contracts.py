import pytest
from app.core.security import Principal
from app.tools.policy import PolicyDenied, ToolPolicy

def test_policy_rejects_missing_permission():
    principal = Principal("tenant", "dealer", "user", frozenset())
    with pytest.raises(PolicyDenied):
        ToolPolicy().authorize(principal, {
            "required_permissions": ["sales.quote"], "status": "PUBLISHED",
            "server_status": "ENABLED", "side_effect": False, "risk_level": "R0",
        })

def test_policy_blocks_high_risk_write_without_confirmation():
    principal = Principal("tenant", "dealer", "user", frozenset({"finance.refund"}))
    with pytest.raises(PolicyDenied):
        ToolPolicy().authorize(principal, {
            "required_permissions": ["finance.refund"], "status": "PUBLISHED",
            "server_status": "ENABLED", "side_effect": True, "risk_level": "R3",
        })
