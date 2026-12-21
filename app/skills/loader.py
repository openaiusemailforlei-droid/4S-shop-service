from __future__ import annotations
from typing import Any
from app.skills.repository import SkillRepository

class SkillLoadError(RuntimeError): pass

class SkillLoader:
    def __init__(self, repository: SkillRepository, max_depth: int = 5, max_nodes: int = 50):
        self.repository, self.max_depth, self.max_nodes = repository, max_depth, max_nodes

    async def load(self, skill_key: str) -> dict[str, Any] | None:
        root = await self.repository.get_published(skill_key)
        if root is None: return None
        visited: dict[str, dict[str, Any]] = {}
        visiting: set[str] = set()
        async def expand(node: dict[str, Any], depth: int) -> None:
            key = node["skill_key"]
            if key in visiting: raise SkillLoadError(f"Dependency cycle detected at {key}")
            if key in visited: return
            if depth > self.max_depth: raise SkillLoadError("Skill dependency depth limit exceeded")
            if len(visited) >= self.max_nodes: raise SkillLoadError("Skill dependency count limit exceeded")
            visiting.add(key)
            children = []
            for dep in node.get("dependencies", []):
                child = await self.repository.get_published(dep["depends_on_skill_key"])
                if child is None:
                    if dep.get("required", True): raise SkillLoadError(f"Required dependency unavailable: {dep['depends_on_skill_key']}")
                    continue
                minimum = dep.get("min_version")
                if minimum is not None and int(child["version"]) < int(minimum):
                    raise SkillLoadError(f"Dependency version is below minimum: {dep['depends_on_skill_key']}")
                await expand(child, depth + 1)
                children.append({"skill_key": child["skill_key"], "version": child["version"]})
            visiting.remove(key)
            node["resolved_dependencies"] = children
            visited[key] = node
        await expand(root, 0)
        root["dependency_graph"] = [{"skill_key": k, "version": v["version"]} for k,v in visited.items()]
        return root
