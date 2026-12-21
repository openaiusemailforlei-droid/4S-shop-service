# 4S Shop Enterprise AI Service

面向汽车 4S 店的企业级 AI Agent 平台。采用 **Single Agent + Skills + MCP Tools** 架构，通过渐进式能力暴露支持大规模 Skill / Tool 注册、检索、加载和执行。

> 当前阶段：Phase 2 — Skill Registry 基础能力。项目按可运行、可测试、可审计的增量方式交付。

## 核心设计原则

- 一个统一 Agent Runtime；Skill 是可加载的业务能力定义，不是独立 Agent。
- MCP Tool 负责原子系统操作；Workflow 负责多步骤业务状态与一致性。
- Skill / Tool 采用目录发现、混合检索、按需加载，不把全部定义塞入每轮 LLM 上下文。
- 身份、租户、门店、角色和权限由可信后端提供，不由 LLM 推断。
- 读操作与写操作分级治理；写操作执行前进行策略校验，必要时要求用户确认。
- DMS / CRM / ERP 等现有业务系统仍是车辆、客户、库存、订单和财务数据的权威来源。

## 技术栈

- Python 3.12+、FastAPI、Pydantic Settings
- PostgreSQL + pgvector、SQLAlchemy 2.x + asyncpg
- pytest、Ruff、Docker Compose
- 后续阶段接入 LangGraph、MCP Python SDK 和 LLM Provider

## 快速启动

```bash
python -m venv .venv
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
# macOS / Linux: source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
# 请将 REGISTRY_ADMIN_TOKEN 修改为足够长的随机密钥
# 首次启动空数据库时会执行 schema.sql 和 0002_skill_registry.sql
docker compose up -d --build
```

API 文档：`http://127.0.0.1:8000/docs`

## Skill Registry API

- GET /api/v1/skills：列出已发布 Skill，支持 domain、keyword、limit、offset。
- GET /api/v1/skills/{skill_key}：加载当前已发布版本及依赖信息。
- POST /api/v1/skills：创建 Skill 和初始 DRAFT 版本。
- POST /api/v1/skills/{skill_key}/versions：创建新的 DRAFT 版本。
- POST /api/v1/skills/{skill_key}/publish?version=N：发布指定版本。
- PUT /api/v1/skills/{skill_key}/dependencies：替换依赖关系，检查循环依赖。

所有写接口必须提供请求头 `X-Registry-Admin-Token`。未配置 REGISTRY_ADMIN_TOKEN 时写接口默认拒绝访问。示例请求：

```bash
curl -X POST http://localhost:8000/api/v1/skills \\
  -H "Content-Type: application/json" \\
  -H "X-Registry-Admin-Token: $REGISTRY_ADMIN_TOKEN" \\
  -d @skill-create.json
```

## Runtime 基础能力

- X-Request-ID 请求追踪和 JSON 结构化日志。
- 统一参数校验、HTTP 与内部异常响应。
- FastAPI 生命周期中释放数据库连接池。

## 数据库迁移注意事项

PostgreSQL 官方容器的 `/docker-entrypoint-initdb.d` 脚本只会在数据目录首次初始化时自动执行。如果已有持久化 volume，需要手动执行：

```bash
docker compose exec -T postgres psql -U app -d four_s_shop < database/migrations/0002_skill_registry.sql
```

生产环境应使用正式迁移工具和受控发布流程；不要通过删除数据库 volume 来应用迁移。

## 测试与质量检查

```bash
pytest
ruff check .
ruff format --check .
```

## 实施路线

- [x] Phase 1A：工程骨架、配置、基础 API、数据库连接入口
- [x] Phase 1B：结构化日志、请求追踪、统一错误处理
- [x] Phase 2A：Skill 元数据、版本、依赖关系、基础注册与加载 API
- [ ] Phase 2B：Skill Loader、依赖展开、Skill 文档校验、Hybrid Search
- [ ] Phase 3：Tool Registry、MCP Client、Tool Schema Loader、执行策略
- [ ] Phase 4：单 Agent Runtime、任务规划、Coverage Validator、执行循环
- [ ] Phase 5：pgvector + BM25 + RRF + Reranker
- [ ] Phase 6：销售、试驾、保养预约、维修工单业务闭环
- [ ] Phase 7：权限、审批、审计、评估与可观测性完善

## 安全提示

不要提交真实 API Key、数据库密码、客户个人信息或生产环境配置。Registry 管理 Token 仅用于当前基础管理 API；正式生产部署仍需接入企业身份认证、RBAC、审计和密钥管理服务。
