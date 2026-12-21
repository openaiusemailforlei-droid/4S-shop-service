from __future__ import annotations
import json
from typing import Any
from pydantic import TypeAdapter
from jsonschema import Draft202012Validator

class SkillValidator:
    def validate(self, definition: dict[str, Any]) -> list[str]:
        errors: list[str] = []
        for key in ("input_schema", "output_schema"):
            schema = definition.get(key) or {}
            try:
                Draft202012Validator.check_schema(schema)
            except Exception as exc:
                errors.append(f"{key}: {exc}")
        content = definition.get("definition_content", "")
        if not isinstance(content, str) or len(content.strip()) < 20:
            errors.append("definition_content must contain meaningful instructions")
        if not definition.get("skill_key") or not definition.get("domain"):
            errors.append("skill_key and domain are required")
        return errors
