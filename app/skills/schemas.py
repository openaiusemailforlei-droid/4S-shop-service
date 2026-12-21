from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


class SkillCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    skill_key: str = Field(pattern=r"^[a-z][a-z0-9_.-]{2,159}$")
    domain: str = Field(min_length=2, max_length=80)
    name: str = Field(min_length=2, max_length=200)
    description: str = Field(min_length=10, max_length=5000)
    keywords: list[str] = Field(default_factory=list, max_length=50)
    examples: list[str] = Field(default_factory=list, max_length=30)
    required_permissions: list[str] = Field(default_factory=list, max_length=50)
    risk_level: str = Field(default="R0", pattern=r"^R[0-4]$")
    input_schema: dict[str, Any] = Field(default_factory=dict)
    output_schema: dict[str, Any] = Field(default_factory=dict)
    definition_content: str = Field(min_length=20, max_length=100_000)
    changelog: str = Field(default="Initial version", max_length=2000)

    @field_validator("keywords", "required_permissions")
    @classmethod
    def normalize_string_lists(cls, values: list[str]) -> list[str]:
        return list(dict.fromkeys(value.strip() for value in values if value.strip()))


class SkillVersionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    input_schema: dict[str, Any] = Field(default_factory=dict)
    output_schema: dict[str, Any] = Field(default_factory=dict)
    definition_content: str = Field(min_length=20, max_length=100_000)
    changelog: str = Field(min_length=3, max_length=2000)


class SkillDependencyItem(BaseModel):
    depends_on_skill_key: str = Field(pattern=r"^[a-z][a-z0-9_.-]{2,159}$")
    required: bool = True
    min_version: int | None = Field(default=None, ge=1)


class SkillDependencyUpdate(BaseModel):
    dependencies: list[SkillDependencyItem] = Field(default_factory=list, max_length=50)
