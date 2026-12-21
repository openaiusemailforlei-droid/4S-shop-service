from typing import Any
from jsonschema import Draft202012Validator, SchemaError
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

class SkillCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    skill_key: str = Field(pattern=r"^[a-z][a-z0-9_.-]{2,159}$")
    domain: str = Field(min_length=2,max_length=80)
    name: str = Field(min_length=2,max_length=200)
    description: str = Field(min_length=10,max_length=5000)
    keywords: list[str] = Field(default_factory=list,max_length=50)
    examples: list[str] = Field(default_factory=list,max_length=30)
    required_permissions: list[str] = Field(default_factory=list,max_length=50)
    risk_level: str = Field(default="R0",pattern=r"^R[0-4]$")
    input_schema: dict[str,Any] = Field(default_factory=dict)
    output_schema: dict[str,Any] = Field(default_factory=dict)
    definition_content: str = Field(min_length=20,max_length=100000)
    changelog: str = Field(default="Initial version",max_length=2000)

    @field_validator("keywords","required_permissions")
    @classmethod
    def normalize_string_lists(cls,values: list[str]) -> list[str]:
        return list(dict.fromkeys(value.strip() for value in values if value.strip()))

    @model_validator(mode="after")
    def validate_json_schemas(self):
        for name in ("input_schema","output_schema"):
            try:
                Draft202012Validator.check_schema(getattr(self,name))
            except SchemaError as exc:
                raise ValueError(f"{name} is not a valid JSON Schema: {exc.message}") from exc
        return self

class SkillVersionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    input_schema: dict[str,Any] = Field(default_factory=dict)
    output_schema: dict[str,Any] = Field(default_factory=dict)
    definition_content: str = Field(min_length=20,max_length=100000)
    changelog: str = Field(min_length=3,max_length=2000)

    @model_validator(mode="after")
    def validate_json_schemas(self):
        for name in ("input_schema","output_schema"):
            try:
                Draft202012Validator.check_schema(getattr(self,name))
            except SchemaError as exc:
                raise ValueError(f"{name} is not a valid JSON Schema: {exc.message}") from exc
        return self

class SkillDependencyItem(BaseModel):
    depends_on_skill_key: str = Field(pattern=r"^[a-z][a-z0-9_.-]{2,159}$")
    required: bool = True
    min_version: int|None = Field(default=None,ge=1)

class SkillDependencyUpdate(BaseModel):
    dependencies: list[SkillDependencyItem] = Field(default_factory=list,max_length=50)
