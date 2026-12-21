from __future__ import annotations
import json
from uuid import uuid4
import httpx

class MCPError(RuntimeError):
    pass

class MCPHttpClient:
    """MCP Streamable HTTP JSON-RPC client for trusted, admin-registered servers."""
    def __init__(self,timeout_seconds: int=30):
        self.timeout_seconds=timeout_seconds

    async def call_tool(self,endpoint: str,tool_name: str,arguments: dict,
                        timeout_seconds: int|None=None,metadata: dict|None=None) -> dict:
        headers={"Accept":"application/json, text/event-stream","Content-Type":"application/json"}
        async with httpx.AsyncClient(timeout=timeout_seconds or self.timeout_seconds) as client:
            init={"jsonrpc":"2.0","id":str(uuid4()),"method":"initialize",
                  "params":{"protocolVersion":"2025-03-26","capabilities":{},
                            "clientInfo":{"name":"4s-shop-agent","version":"1.0.0"}}}
            initialized=await client.post(endpoint,json=init,headers=headers)
            if initialized.status_code>=400:
                raise MCPError(f"MCP initialize failed with HTTP {initialized.status_code}")
            protocol_version="2025-03-26"
            try:
                init_body=initialized.json()
                protocol_version=init_body.get("result",{}).get("protocolVersion",protocol_version)
            except ValueError:
                pass
            headers["MCP-Protocol-Version"]=protocol_version
            session_id=initialized.headers.get("Mcp-Session-Id")
            if session_id:
                headers["Mcp-Session-Id"]=session_id
            await client.post(endpoint,json={"jsonrpc":"2.0","method":"notifications/initialized"},
                              headers=headers)
            params={"name":tool_name,"arguments":arguments}
            if metadata:
                params["_meta"]={"com.4s-shop/actor":metadata}
            response=await client.post(endpoint,json={"jsonrpc":"2.0","id":str(uuid4()),
                "method":"tools/call","params":params},headers=headers)
            if response.status_code>=400:
                raise MCPError(f"MCP tool call failed with HTTP {response.status_code}")
            body=response.text
            if "text/event-stream" in response.headers.get("content-type",""):
                events=[line[5:].strip() for line in body.splitlines() if line.startswith("data:")]
                body=next((event for event in reversed(events) if event),"")
            try:
                payload=json.loads(body)
            except json.JSONDecodeError as exc:
                raise MCPError("MCP server returned invalid JSON-RPC") from exc
            if payload.get("error"):
                error=payload["error"]
                raise MCPError(f"MCP protocol error {error.get('code')}: {error.get('message')}")
            result=payload.get("result") or {}
            if result.get("isError"):
                raise MCPError("MCP tool reported an execution error")
            return result
