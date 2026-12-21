import secrets
from typing import Annotated, Any
from uuid import uuid4
from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field, HttpUrl
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import get_settings
from app.infrastructure.db import get_session

router=APIRouter(prefix="/api/v1/registry",tags=["registry"])
Session=Annotated[AsyncSession,Depends(get_session)]

async def require_admin(x_registry_admin_token: Annotated[str|None,Header()]=None):
    expected=get_settings().registry_admin_token
    if not expected or not x_registry_admin_token or not secrets.compare_digest(expected,x_registry_admin_token):
        raise HTTPException(status_code=403,detail="Registry administrator access required")

class ServerCreate(BaseModel):
    server_key: str=Field(min_length=2,max_length=120,pattern=r"^[a-z0-9][a-z0-9._-]+$")
    name: str=Field(min_length=1,max_length=200)
    endpoint: HttpUrl
    transport: str="streamable_http"
    config: dict[str,Any]=Field(default_factory=dict)

class ToolCreate(BaseModel):
    server_key: str
    tool_key: str=Field(min_length=2,max_length=160,pattern=r"^[a-zA-Z0-9_.-]+$")
    name: str
    description: str
    input_schema: dict[str,Any]
    output_schema: dict[str,Any]|None=None
    required_permissions: list[str]=Field(default_factory=list)
    risk_level: str="R0"
    side_effect: bool=False
    timeout_seconds: int=Field(default=30,ge=1,le=180)

class SkillToolMapping(BaseModel):
    skill_key: str
    tool_key: str
    required: bool=True

@router.post("/mcp-servers",status_code=201,dependencies=[Depends(require_admin)])
async def create_server(payload: ServerCreate,session: Session):
    server_id=uuid4()
    try:
        await session.execute(text("""
          INSERT INTO registry.mcp_server(server_id,server_key,name,endpoint,transport,status,config)
          VALUES(:id,:key,:name,:endpoint,:transport,'DISABLED',CAST(:config AS jsonb))
        """),{"id":server_id,"key":payload.server_key,"name":payload.name,
             "endpoint":str(payload.endpoint),"transport":payload.transport,
             "config":__import__("json").dumps(payload.config)})
        await session.commit()
    except Exception:
        await session.rollback()
        raise
    return {"server_id":str(server_id),"server_key":payload.server_key,"status":"DISABLED"}

@router.post("/mcp-servers/{server_key}/enable",dependencies=[Depends(require_admin)])
async def enable_server(server_key: str,session: Session):
    result=await session.execute(text("""
      UPDATE registry.mcp_server SET status='ENABLED'
      WHERE server_key=:key AND transport IN ('streamable_http','http')
      RETURNING server_key
    """),{"key":server_key})
    row=result.first()
    if row is None:
        raise HTTPException(status_code=404,detail="MCP server not found or transport unsupported")
    await session.commit()
    return {"server_key":server_key,"status":"ENABLED"}

@router.post("/tools",status_code=201,dependencies=[Depends(require_admin)])
async def create_tool(payload: ToolCreate,session: Session):
    if payload.risk_level not in {"R0","R1","R2","R3","R4"}:
        raise HTTPException(status_code=422,detail="Invalid risk level")
    server=await session.execute(text("SELECT server_id FROM registry.mcp_server WHERE server_key=:key"),
                                 {"key":payload.server_key})
    row=server.first()
    if row is None:
        raise HTTPException(status_code=404,detail="MCP server not found")
    tool_id=uuid4()
    await session.execute(text("""
      INSERT INTO registry.tool_definition
      (tool_id,server_id,tool_key,name,description,input_schema,output_schema,
       required_permissions,risk_level,side_effect,timeout_seconds,status)
      VALUES(:id,:server_id,:key,:name,:description,CAST(:input AS jsonb),
       CAST(:output AS jsonb),:permissions,:risk,:side_effect,:timeout,'DRAFT')
    """),{"id":tool_id,"server_id":row[0],"key":payload.tool_key,"name":payload.name,
         "description":payload.description,"input":__import__("json").dumps(payload.input_schema),
         "output":__import__("json").dumps(payload.output_schema) if payload.output_schema else None,
         "permissions":payload.required_permissions,"risk":payload.risk_level,
         "side_effect":payload.side_effect,"timeout":payload.timeout_seconds})
    await session.commit()
    return {"tool_id":str(tool_id),"tool_key":payload.tool_key,"status":"DRAFT"}

@router.post("/tools/{tool_key}/publish",dependencies=[Depends(require_admin)])
async def publish_tool(tool_key: str,session: Session):
    result=await session.execute(text("""
      UPDATE registry.tool_definition SET status='PUBLISHED'
      WHERE tool_key=:key RETURNING tool_key
    """),{"key":tool_key})
    if result.first() is None:
        raise HTTPException(status_code=404,detail="Tool not found")
    await session.commit()
    return {"tool_key":tool_key,"status":"PUBLISHED"}

@router.post("/skill-tool-mappings",dependencies=[Depends(require_admin)])
async def map_tool(payload: SkillToolMapping,session: Session):
    result=await session.execute(text("""
      INSERT INTO registry.skill_tool_mapping(skill_id,tool_id,required)
      SELECT s.skill_id,t.tool_id,:required FROM registry.skill_definition s
      CROSS JOIN registry.tool_definition t
      WHERE s.skill_key=:skill AND t.tool_key=:tool
      ON CONFLICT(skill_id,tool_id) DO UPDATE SET required=EXCLUDED.required
      RETURNING skill_id
    """),{"required":payload.required,"skill":payload.skill_key,"tool":payload.tool_key})
    if result.first() is None:
        raise HTTPException(status_code=404,detail="Skill or Tool not found")
    await session.commit()
    return {"skill_key":payload.skill_key,"tool_key":payload.tool_key,"mapped":True}
