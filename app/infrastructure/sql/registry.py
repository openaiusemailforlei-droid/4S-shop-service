from __future__ import annotations

import re
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.sql.elements import TextClause

_SQL_ID = re.compile(r"^\\s*--\\s*name:\\s*([a-zA-Z0-9_.-]+)\\s*$", re.MULTILINE)


class SQLRegistry:
    """Loads named SQL statements from app/sql and exposes them by stable SQL ID."""

    def __init__(self, root: Path | None = None) -> None:
        self.root = root or Path(__file__).resolve().parents[1] / "sql"
        self._statements: dict[str, TextClause] = {}
        self.reload()

    def reload(self) -> None:
        statements: dict[str, TextClause] = {}
        if not self.root.exists():
            raise RuntimeError(f"SQL directory does not exist: {self.root}")
        for path in sorted(self.root.rglob("*.sql")):
            source = path.read_text(encoding="utf-8")
            match = _SQL_ID.match(source)
            if match is None:
                raise ValueError(f"SQL file must start with '-- name: <sql_id>': {path}")
            sql_id = match.group(1)
            if sql_id in statements:
                raise ValueError(f"Duplicate SQL ID '{sql_id}' in {path}")
            statement = source[match.end():].strip()
            if not statement:
                raise ValueError(f"SQL statement is empty: {path}")
            statements[sql_id] = text(statement)
        self._statements = statements

    def get(self, sql_id: str) -> TextClause:
        try:
            return self._statements[sql_id]
        except KeyError as exc:
            raise KeyError(f"SQL ID is not registered: {sql_id}") from exc

    def ids(self) -> tuple[str, ...]:
        return tuple(sorted(self._statements))


sql_registry = SQLRegistry()
