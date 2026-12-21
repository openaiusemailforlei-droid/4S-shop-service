import pytest
from app.agent.planning import TaskPlanValidator

def test_plan_rejects_skill_not_in_retrieved_candidates():
    with pytest.raises(ValueError):
        TaskPlanValidator().validate({"steps":[{"skill_key":"finance.refund",
            "objective":"Process refund","depends_on":[]}]},{"sales.quote"})

def test_plan_rejects_dependency_cycle():
    data={"steps":[
        {"skill_key":"sales.quote","objective":"Prepare quote","depends_on":["sales.order"]},
        {"skill_key":"sales.order","objective":"Create order","depends_on":["sales.quote"]},
    ]}
    with pytest.raises(ValueError):
        TaskPlanValidator().validate(data,{"sales.quote","sales.order"})

def test_plan_accepts_valid_multi_skill_dependency():
    data={"steps":[
        {"skill_key":"sales.vehicle_search","objective":"Find vehicle","depends_on":[]},
        {"skill_key":"sales.quotation","objective":"Prepare quotation",
         "depends_on":["sales.vehicle_search"]},
    ]}
    plan=TaskPlanValidator().validate(data,{"sales.vehicle_search","sales.quotation"})
    assert len(plan.steps)==2
