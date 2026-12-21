# 4S Shop Enterprise AI Service

面向汽车 4S 店的企业级 AI Agent 平台。采用 **Single Agent + Skills + MCP Tools** 架构，通过渐进式能力暴露支持大规模 Skill / Tool 注册、检索、加载和执行。

> 当前阶段：Phase 1B — 基础 Runtime 完善。项目按可运行、可测试、可审计的增量方式交付。

## 核心设计原则

- 一个统一 Agent Runtime；Skill 是可加载的业务能力定义，不是独立 Agent。
- MCP Tool 负责原子系统操作；Workflow 负责多步骤业务状态与一致性。
- Skill / Tool 采用目录发现、混合检索、按需加载，不把全部定义塞入每轮 LLM 上下文。
- 身份、租户、门店、角色和权限由可信后端提供，不由 LLM 推断。
- 读操作与写操作分级治理；写操作执行前进行策略校验，必要时要求用户确认。
- DMS / CRM / ERP 等现有业务系统仍是车辆、客户、库存、订单和财务数据的权威来源。

## 业务范围

1. 车辆销售：车型咨询、库存查询、报价、试驾和销售订单。
2. 售后服务：保养建议、维修诊断辅助、预约和维修工单。
3. 客户管理：客户档案、跟进、投诉和满意度。
4. 配件管理：配件查询、适配、库存和调拨。
5. 财务结算：收款、退款、发票和结算。
6. 经营管理：销售、售后、库存和客户经营分析。

## 技术栈

- Python 3.12+
- FastAPI + Pydantic Settings
- PostgreSQL（后续启用 pgvector 与全文检索）
- SQLAlchemy 2.x + asyncpg
- pytest + Ruff + mypy
- Docker / Docker Compose
- LangGraph、MCP Python SDK、LLM Provider 将在后续阶段接入

## Runtime 基础能力

- 请求追踪：所有响应包含 X-Request-ID，支持合法调用方追踪 ID。
- 结构化日志：JSON 格式，记录请求耗时、HTTP 状态和 Request ID。
- 统一错误：校验错误、HTTP 错误和内部错误使用统一 JSON envelope；不向客户端暴露堆栈或内部异常。
- 生命周期：应用启动时配置日志，关闭时释放数据库连接池。

## 快速启动

```bash
python -m venv .venv
# Windows PowerShell
.venv\\Scripts\\Activate.ps1
# macOS / Linux
# source .venv/bin/activate

pip install -e ".[dev]"
cp .env.example .env
uvicorn app.main:app --reload
```

API 文档：`http://127.0.0.1:8000/docs`

健康检查：
- `GET /health/live`：进程存活检查
- `GET /health/ready`：依赖就绪检查（当前阶段检查 PostgreSQL）

启动 PostgreSQL：

```bash
docker compose up -d postgres
```

运行测试：

```bash
pytest
ruff check .
ruff format --check .
```

## 目录结构

```text
app/
  api/routes/          # HTTP API
  core/                # 配置与基础设施约定
  infrastructure/db/   # 数据库连接与会话
  schemas/             # API DTO
  main.py              # FastAPI composition root
database/
  migrations/          # 数据库迁移脚本
  schema.sql           # 初始数据库 schema 规划
docs/
  architecture/        # 架构与执行流程
  adr/                 # Architecture Decision Records
tests/
  unit/
  integration/
skills/                # 版本化 Skill 定义（后续阶段）
mcp_servers/           # MCP Server 集成边界（后续阶段）
workflow/              # 业务流程定义（后续阶段）
```

## 实施路线

- [x] Phase 1A：仓库初始化、工程骨架、配置、基础 API、数据库连接入口、测试与架构文档
- [x] Phase 1B：结构化日志、请求追踪、错误模型、启动/关闭生命周期
- [ ] Phase 2：Skill Registry、版本管理、依赖管理、Skill Loader
- [ ] Phase 3：Tool Registry、MCP Client、Tool Schema Loader、执行策略
- [ ] Phase 4：单 Agent Runtime、任务规划、Coverage Validator、执行循环
- [ ] Phase 5：PostgreSQL + pgvector + BM25 + RRF + Reranker
- [ ] Phase 6：销售、试驾、保养预约、维修工单业务闭环
- [ ] Phase 7：权限、审批、审计、评估与可观测性完善

## 安全提示

不要提交真实 API Key、数据库密码、客户个人信息或生产环境配置。所有密钥通过环境变量或密钥管理服务注入。