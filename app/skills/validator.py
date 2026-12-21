from __future__ import annotations
from typing import Any
from jsonschema import Draft202012Validator, SchemaError

class SkillValidator:
    def validate(self, definition: dict[str, Any]) -> list[str]:
        errors: list[str] = []
        for field in ("input_schema", "output_schema"):
            schema = definition.get(field) or {}
            try:
                Draft202012Validator.check_schema(schema)
            except SchemaError as exc:
                errors.append(f"{field}: {exc.message}")
        body = definition.get("definition_content")
        if not isinstance(body, str) or len(body.strip()) < 20:
            errors.append("definition_content must contain at least 20 non-whitespace characters")
        if not definition.get("skill_key") or not definition.get("domain"):
            errors.append("skill_key and domain are required")
        return errors
