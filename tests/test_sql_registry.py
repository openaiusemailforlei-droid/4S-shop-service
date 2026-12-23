from pathlib import Path

import pytest

from app.infrastructure.sql.registry import SQLRegistry


def test_registry_loads_named_statements():
    registry = SQLRegistry()
    assert "agent.task.create" in registry.ids()
    assert "agent.task.update_status" in registry.ids()
    assert "audit.agent_tool_executed" in registry.ids()


def test_registry_rejects_missing_sql_id():
    registry = SQLRegistry()
    with pytest.raises(KeyError, match="SQL ID is not registered"):
        registry.get("missing.statement")


def test_registry_rejects_duplicate_sql_ids(tmp_path: Path):
    (tmp_path / "one.sql").write_text("-- name: duplicate.id\nSELECT 1", encoding="utf-8")
    (tmp_path / "two.sql").write_text("-- name: duplicate.id\nSELECT 2", encoding="utf-8")
    with pytest.raises(ValueError, match="Duplicate SQL ID"):
        SQLRegistry(tmp_path)


def test_registry_rejects_unnamed_sql(tmp_path: Path):
    (tmp_path / "bad.sql").write_text("SELECT 1", encoding="utf-8")
    with pytest.raises(ValueError, match="must start"):
        SQLRegistry(tmp_path)
