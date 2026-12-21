from __future__ import annotations
from collections import defaultdict,deque
from pydantic import BaseModel,Field

class PlannedSkillStep(BaseModel):
    skill_key: str
    objective: str=Field(min_length=3,max_length=500)
    depends_on: list[str]=Field(default_factory=list)

class TaskPlan(BaseModel):
    steps: list[PlannedSkillStep]=Field(min_length=1,max_length=5)

class TaskPlanValidator:
    def validate(self,plan_data: dict,available_skill_keys: set[str]) -> TaskPlan:
        plan=TaskPlan.model_validate(plan_data)
        keys=[step.skill_key for step in plan.steps]
        if len(keys)!=len(set(keys)):
            raise ValueError("A Skill may appear only once in a task plan")
        unknown=set(keys)-available_skill_keys
        if unknown:
            raise ValueError(f"Plan references Skills not retrieved: {sorted(unknown)}")
        key_set=set(keys)
        position={key:index for index,key in enumerate(keys)}
        graph=defaultdict(list)
        indegree={key:0 for key in keys}
        for step in plan.steps:
            for dependency in step.depends_on:
                if dependency not in key_set:
                    raise ValueError(f"Unknown plan dependency: {dependency}")
                if position[dependency]>=position[step.skill_key]:
                    raise ValueError("Task plan dependencies must precede dependent steps")
                graph[dependency].append(step.skill_key)
                indegree[step.skill_key]+=1
        queue=deque(key for key,degree in indegree.items() if degree==0)
        visited=0
        while queue:
            current=queue.popleft()
            visited+=1
            for child in graph[current]:
                indegree[child]-=1
                if indegree[child]==0:
                    queue.append(child)
        if visited!=len(keys):
            raise ValueError("Task plan contains a dependency cycle")
        return plan
