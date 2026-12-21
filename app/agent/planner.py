from __future__ import annotations
from uuid import uuid4
from app.agent.models import AgentTask, TaskStep

class TaskPlanner:
    """Deterministic safe baseline planner. LLM planners can implement this interface."""
    def plan(self, task: AgentTask) -> AgentTask:
        text = task.user_message.lower()
        domain = "sales" if any(x in text for x in ("车型","车辆","报价","库存","试驾","车价")) else (
            "aftersales" if any(x in text for x in ("保养","维修","故障","工单","预约")) else
            "crm" if any(x in text for x in ("客户","投诉","跟进")) else
            "analytics" if any(x in text for x in ("报表","经营","分析")) else None)
        task.steps = [TaskStep(step_id=str(uuid4()), description=task.user_message,
                               input={"domain_hint": domain})]
        task.status = "PLANNED"
        return task
