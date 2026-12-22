# 4S Shop Enterprise AI Service

面向汽车 4S 店的企业级 AI Agent 平台，采用 **Single Agent + Skills + MCP Tools + Workflow + RAG**。本仓库提供统一运行时、能力注册、工具注册、知识检索和业务流程状态基础设施。DMS/CRM/ERP 仍是业务数据权威来源。

## 架构分层

- **API / Security**：FastAPI、请求追踪、可信 Principal 注入、租户与门店边界。
- **Agent Runtime**：单一执行循环、多 Skill 任务规划、LLM Function Calling、工具调用上限、任务持久化和调用审计。
- **Conversation & Context**：持久化会话消息、分层摘要存储、Artifact、Token 预算下的近期上下文选择。
- **Skill Registry**：定义、版本、发布、依赖关系、按需加载、权限过滤和混合检索。
- **Skill Retrieval**：PostgreSQL FTS + pgvector Dense Search + RRF 候选融合；可选 Cohere-compatible Reranker 二次精排，失败时自动回退到 RRF。
- **Tool / MCP**：MCP Server 与 Tool Registry、JSON Schema 校验、Streamable HTTP JSON-RPC 客户端。
- **Workflow**：持久化业务流程实例、状态转换和乐观锁。
- **Knowledge / RAG**：文本导入、分块、租户/领域隔离、FTS + Dense Vector + RRF 混合检索，可选 Reranker 精排。
- **Audit / Persistence**：任务、工具调用、审批、审计数据模型。

## 技术栈

Python 3.12+、FastAPI、SQLAlchemy 2.x、PostgreSQL 16 + pgvector、httpx、JSON Schema、pytest、Ruff、Docker Compose。

## 启动

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\Activate.ps1
# Linux/macOS: source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
docker compose up -d --build
```

API 文档：http://127.0.0.1:8000/docs

## API 目录

| API | 用途 |
|---|---|
| GET /health/live | 存活探针 |
| GET /health/ready | 数据库就绪探针 |
| /api/v1/skills | Skill 目录、详情、版本、发布、依赖 |
| POST /api/v1/skills/embeddings/reindex | 管理员批量补齐已发布 Skill 的向量 |
| /api/v1/registry/mcp-servers | MCP Server 注册与启用 |
| /api/v1/registry/tools | Tool 注册与发布、Skill 映射 |
| POST /api/v1/agent/chat | 单 Agent 对话；可传 conversation_id 继续多轮会话，不传则自动创建会话 |
| POST /api/v1/conversations | 创建会话 |
| GET /api/v1/conversations/{conversation_id} | 查询会话及最近消息 |
| GET /api/v1/conversations/artifacts/{artifact_id} | 读取当前用户有权访问的文本 Artifact |
| POST /api/v1/knowledge/documents | 知识文档导入和分块（新文档默认 REVIEW） |
| PATCH /api/v1/knowledge/documents/{document_id}/lifecycle | 管理员发布、撤销或标记过期 |
| POST /api/v1/knowledge/search | 仅检索有效期内已发布文档，并返回来源与版本溯源字段 |
| POST /api/v1/knowledge/embeddings/reindex | 管理员补齐历史知识块向量 |
| /api/v1/workflows | Workflow 创建、读取、状态转换、步骤、Checkpoint、人工任务和补偿启动 |

Registry 和知识向量重建接口要求 `X-Registry-Admin-Token`。Agent、会话、知识库和 Workflow API 需要可信 Principal。默认不信任客户端身份 Header；只有显式设置 `ALLOW_DEV_IDENTITY_HEADERS=true` 且 `APP_ENV=local` 时才允许本地开发 Header。生产必须接入 OIDC/JWT 或网关认证中间件，并把验证后的 Principal 写入 `request.state.principal`。

## 数据库迁移

按顺序执行 `database/schema.sql`、`0002_skill_registry.sql` 至 `0009_durable_workflow_saga.sql`。空 volume 首次启动由 Compose 初始化脚本执行；已有 volume 必须显式执行尚未应用的迁移：

```bash
docker compose exec -T postgres psql -U app -d four_s_shop < database/migrations/0008_conversation_context.sql
docker compose exec -T postgres psql -U app -d four_s_shop < database/migrations/0009_durable_workflow_saga.sql
```

不要删除持久化 volume 来强制执行迁移。生产建议使用 Alembic 或等效受控迁移流程。

## Durable Workflow 与 Saga

迁移 `0009_durable_workflow_saga.sql` 增加 Workflow Step、Checkpoint、Human Task、Saga Instance/Step、Workflow Event 和 Outbox 表。Workflow 支持等待用户、等待审批、等待外部事件、重试、补偿中及补偿失败等状态。

- `POST /api/v1/workflows/{workflow_id}/steps`：登记有序步骤、幂等键和补偿 Tool。
- `POST /api/v1/workflows/{workflow_id}/checkpoints`：保存恢复快照。
- `POST /api/v1/workflows/{workflow_id}/human-tasks`：挂起流程并创建人工任务。
- `POST /api/v1/workflows/human-tasks/{human_task_id}/resolve`：人工审批/补充信息后记录决定；批准会写入恢复 Outbox 事件。
- `POST /api/v1/workflows/{workflow_id}/compensate`：为已成功的副作用步骤创建反向 Saga 步骤。

`DurableWorkflowRepository.claim_next_step` 使用 PostgreSQL 行锁与 `SKIP LOCKED` 领取步骤；步骤执行器必须以持久化 idempotency key 调用真实 Tool，并在外部调用成功后提交结果。补偿执行同样由 worker 领取 Saga step。数据库状态与 Outbox 事件在同一事务内写入，后续需要 Outbox Publisher/Worker 消费事件。

**当前边界：** 本阶段实现的是 Durable Workflow 的持久化模型与执行原语，并非完整后台 Worker。还没有接入真实 MCP Tool 的统一步骤执行器、Outbox Publisher、定时恢复调度、自动失败触发补偿、人工任务 Inbox 查询，以及真实业务系统的补偿合同。未完成这些部分前，不应开放有副作用的生产 Tool。

## 会话上下文管理

`POST /api/v1/agent/chat` 请求示例：

```json
{
  "conversation_id": "可选的既有会话 UUID",
  "message": "继续分析刚才的维修案例"
}
```

首次不传 `conversation_id` 时自动创建会话；响应会返回 `conversation_id`，后续轮次传回该 ID。消息原文保存在 `agent.conversation_message`，历史摘要版本保存在 `agent.conversation_summary`，长文本可保存为 `agent.artifact`，上下文选择快照保存在 `agent.context_snapshot`。上下文构建器优先保留最近的连续消息尾部，并限制摘要与消息的估算 Token 总量。

`CONVERSATION_CONTEXT_MAX_TOKENS` 默认 12000，`CONVERSATION_SUMMARY_RESERVE_TOKENS` 默认 2000。Token 估算为中英文混合文本的轻量近似值，不等同于具体模型 tokenizer。摘要生成/自动压缩调度、Artifact 对象存储后端、Artifact 分块向量检索、长期记忆自动提取与检索仍需后续阶段实现；目前提供对应持久化结构和基础接口，不应宣称这些自动化能力已完成。

## 配置

- `LLM_API_KEY`、`LLM_BASE_URL`、`LLM_MODEL`：OpenAI-compatible Chat Completions，可接 DeepSeek 或兼容网关。
- `EMBEDDING_API_KEY`、`EMBEDDING_BASE_URL`、`EMBEDDING_MODEL`：独立配置的 OpenAI-compatible Embeddings API。数据库向量列固定为 1536 维。
- `RERANKER_API_KEY`、`RERANKER_BASE_URL`、`RERANKER_MODEL`：可选 Cohere v2-compatible Rerank API。
- `CONVERSATION_CONTEXT_MAX_TOKENS`：每轮会话历史和摘要的估算 Token 预算。
- `CONVERSATION_SUMMARY_RESERVE_TOKENS`：历史摘要预算。
- `MAX_TOOL_CALLS`：每次 Agent 运行最大工具调用数。

## 质量检查

```bash
pytest -q
ruff check .
```

CI 使用 PostgreSQL 16 + pgvector 服务容器执行真实数据库检索集成测试。评测数据集标注规范见 `docs/evaluation/retrieval-dataset.md`。

## 当前明确边界

1. LLM 未配置、MCP Server 未启用或连接失败时明确报错，不模拟成功。
2. 所有有副作用的 Tool 当前默认拒绝执行；在持久化幂等键、审批/确认和补偿机制完成前，不开放报价创建、预约、工单提交、退款等写操作。
3. 检索质量的真实准确率仍需业务人员标注数据集并执行评测。
4. Knowledge ingestion 当前接收纯文本；PDF/Office 解析和 OCR 仍需接入正式 pipeline。
5. Workflow 目前提供持久化实例和通用状态转换，尚不是完整 Durable Workflow/Saga 执行引擎。
6. 生产还需接入真实 DMS/CRM/ERP 合同、认证、网络出口 allowlist、密钥管理、备份、监控和安全测试。
