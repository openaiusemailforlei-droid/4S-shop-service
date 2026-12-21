from __future__ import annotations
from typing import Any
from uuid import uuid4
from app.agent.models import ActorContext, AgentTask
from app.agent.planner import TaskPlanner
from app.skills.loader import SkillLoader
from app.skills.retriever import SkillRetriever
from app.tools.policy import ToolPolicy
from app.tools.executor import ToolExecutor

class AgentRuntime:
    def __init__(self, retriever: SkillRetriever, loader: SkillLoader,
                 executor: ToolExecutor, policy: ToolPolicy) -> None:
        self.retriever, self.loader, self.executor, self.policy = retriever, loader, executor, policy
        self.planner = TaskPlanner()

    async def run(self, message: str, actor: ActorContext) -> dict[str, Any]:
        task = self.planner.plan(AgentTask(task_id=str(uuid4()), user_message=message, actor=actor))
        hint = task.steps[0].input.get("domain_hint")
        candidates = await self.retriever.search(message, domain=hint, permissions=actor.permissions, limit=8)
        if not candidates:
            return {"task_id": task.task_id, "status": "NOT_FOUND",
                    "message": "当前能力目录中没有找到可安全执行的匹配能力。请补充业务目标或联系管理员配置 Skill。"}
        selected = candidates[0]
        skill = await self.loader.load(selected["skill_key"])
        if skill is None:
            return {"task_id": task.task_id, "status": "NOT_FOUND", "message": "匹配的 Skill 当前不可用。"}
        task.steps[0].skill_key = skill["skill_key"]
        return {"task_id": task.task_id, "status": "READY_FOR_TOOL_DISCOVERY",
                "selected_skill": skill, "candidates": candidates,
                "message": "已匹配业务能力。该 Skill 尚未自动执行任何写操作；需由已注册 Tool、权限策略和必要的用户确认共同决定下一步。"}
