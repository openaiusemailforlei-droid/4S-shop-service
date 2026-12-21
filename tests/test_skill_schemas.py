import pytest
from pydantic import ValidationError

from app.skills.schemas import SkillCreate, SkillDependencyUpdate


def test_skill_key_must_be_stable_machine_identifier() -> None:
    with pytest.raises(ValidationError):
        SkillCreate(
            skill_key="Vehicle Quotation", domain="sales", name="Vehicle quotation",
            description="Create a vehicle quotation",
            definition_content="Detailed skill instruction body is long enough.",
        )


def test_skill_keywords_are_normalized_and_deduplicated() -> None:
    payload = SkillCreate(
        skill_key="sales.vehicle_quotation", domain="sales", name="Vehicle quotation",
        description="Create a vehicle quotation for a customer",
        keywords=[" quotation ", "vehicle", "quotation"],
        definition_content="Detailed skill instruction body is long enough.",
    )
    assert payload.keywords == ["quotation", "vehicle"]


def test_dependency_payload_rejects_invalid_version() -> None:
    with pytest.raises(ValidationError):
        SkillDependencyUpdate(
            dependencies=[{"depends_on_skill_key": "sales.vehicle_search", "min_version": 0}]
        )
