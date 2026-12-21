from __future__ import annotations
from typing import Any
from app.skills.repository import SkillRepository

class SkillLoadError(RuntimeError):
    pass

class SkillLoader:
    def __init__(self,repository: SkillRepository,max_depth: int=5,max_nodes: int=40):
        self.repository,self.max_depth,self.max_nodes=repository,max_depth,max_nodes

    async def load(self,skill_key: str) -> dict[str,Any]|None:
        root=await self.repository.get_published(skill_key)
        if root is None:
            return None
        visited: dict[str,dict[str,Any]]={}
        visiting: set[str]=set()

        async def expand(node: dict[str,Any],depth: int) -> None:
            key=node["skill_key"]
            if key in visiting:
                raise SkillLoadError(f"Dependency cycle detected: {key}")
            if key in visited:
                return
            if depth>self.max_depth or len(visited)>=self.max_nodes:
                raise SkillLoadError("Skill dependency expansion limit exceeded")
            visiting.add(key)
            resolved=[]
            for dep in node.get("dependencies",[]):
                child_key=dep["depends_on_skill_key"]
                child=await self.repository.get_published(child_key)
                if child is None:
                    if dep.get("required",True):
                        raise SkillLoadError(f"Required dependency is not published: {child_key}")
                    continue
                if dep.get("min_version") and int(child["version"])<int(dep["min_version"]):
                    raise SkillLoadError(f"Dependency version requirement not met: {child_key}")
                await expand(child,depth+1)
                resolved.append({"skill_key":child_key,"version":child["version"]})
            visiting.remove(key)
            node["resolved_dependencies"]=resolved
            visited[key]=node

        await expand(root,0)
        root["dependency_graph"]=[{"skill_key":key,"version":item["version"]}
                                  for key,item in visited.items()]
        root["dependency_definitions"]=[item for key,item in visited.items() if key!=skill_key]
        return root
