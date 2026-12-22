# 4S Shop Enterprise AI Service

面向汽车 4S 店的企业级 AI Agent 平台，采用 **Single Agent + Skills + MCP Tools + Workflow + RAG**。本仓库提供统一运行时、能力注册、工具注册、知识检索和业务流程状态基础设施。DMS/CRM/ERP 仍是业务数据权威来源。

## 架构分层

- **API / Security**：FastAPI、请求追踪、可信 Principal 注入、租户与门店边界。
- **Agent Runtime**：单一执行循环、多 Skill 任务规划、LLM Function Calling、工具调用上限、任务持久化和调用审计。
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
| /api/v1/registry/tools | Tool 注册、发布、Skill 映射 |
| POST /api/v1/agent/chat | 单 Agent 对话与 Function Calling |
| POST /api/v1/knowledge/documents | 知识文档导入和分块（新文档默认 REVIEW） |
| PATCH /api/v1/knowledge/documents/{document_id}/lifecycle | 管理员发布、撤销或标记过期 |
| POST /api/v1/knowledge/search | 仅检索有效期内已发布文档，并返回来源与版本溯源字段 |
| POST /api/v1/knowledge/embeddings/reindex | 管理员补齐历史知识块向量 |
| /api/v1/workflows | 持久化 Workflow 创建、读取和状态转换 |

Registry 和知识向量重建接口要求 `X-Registry-Admin-Token`。Agent、知识库和 Workflow API 需要可信 Principal。默认不信任客户端身份 Header；只有显式设置 `ALLOW_DEV_IDENTITY_HEADERS=true` 且 `APP_ENV=local` 时才允许本地开发 Header。生产必须接入 OIDC/JWT 或网关认证中间件，并把验证后的 Principal 写入 `request.state.principal`。

知识写入要求 `knowledge.write`，检索要求 `knowledge.read`。Tool 执行时，Runtime 将租户、门店和用户上下文作为 MCP 元数据传递；MCP Server 必须验证该上下文并执行自身授权，不能仅信任客户端参数。

## 数据库迁移

按顺序执行 `database/schema.sql`、`database/migrations/0002_skill_registry.sql`、`database/migrations/0003_runtime_platform.sql`、`database/migrations/0004_skill_dense_search.sql`、`database/migrations/0005_knowledge_dense_search.sql`、`database/migrations/0006_knowledge_source_governance.sql`、`database/migrations/0007_knowledge_lifecycle_history.sql`。空 volume 首次启动由 Compose 初始化脚本执行；已有 volume 必须显式执行尚未应用的迁移：

```bash
docker compose exec -T postgres psql -U app -d four_s_shop < database/migrations/0003_runtime_platform.sql
docker compose exec -T postgres psql -U app -d four_s_shop < database/migrations/0004_skill_dense_search.sql
docker compose exec -T postgres psql -U app -d four_s_shop < database/migrations/0005_knowledge_dense_search.sql
docker compose exec -T postgres psql -U app -d four_s_shop < database/migrations/0006_knowledge_source_governance.sql\ndocker compose exec -T postgres psql -U app -d four_s_shop < database/migrations/0007_knowledge_lifecycle_history.sql
```

不要删除持久化 volume 来强制执行迁移。生产建议使用 Alembic 或等效受控迁移流程。

## 配置

- `LLM_API_KEY`、`LLM_BASE_URL`、`LLM_MODEL`：OpenAI-compatible Chat Completions，可接 DeepSeek 或兼容网关。
- `EMBEDDING_API_KEY`、`EMBEDDING_BASE_URL`、`EMBEDDING_MODEL`：独立配置的 OpenAI-compatible Embeddings API。数据库向量列固定为 1536 维。
- `RERANKER_API_KEY`、`RERANKER_BASE_URL`、`RERANKER_MODEL`：可选 Cohere v2-compatible Rerank API；不配置时保留 RRF 排序，服务异常时自动降级到 RRF。
- `REGISTRY_ADMIN_TOKEN`：Registry 管理接口令牌。
- `ALLOW_DEV_IDENTITY_HEADERS`：仅本地开发时允许 Header Principal。
- `MAX_TOOL_CALLS`：每次对话最大工具调用数。
- `CONFIRMATION_SECRET`：为后续签名确认流程预留，必须在部署前替换。

Skill 发布后，管理员可调用 Skill reindex 接口补齐向量。知识文档导入时会自动分块并生成 Embedding；未配置 Embedding 服务时只执行 FTS 写入和检索。对于已有的无向量知识块，管理员可调用知识 reindex 接口，每次最多回填 64 条，重复调用直到 `remaining=0`。

## 质量检查

```bash
pytest -q
ruff check .
```

CI 使用 PostgreSQL 16 + pgvector 服务容器，并设置 `TEST_DATABASE_URL` 执行真实数据库检索集成测试。该测试直接调用 KnowledgeService 与 SkillRetriever 的 SQL，验证知识租户/领域隔离以及 Skill 领域/权限过滤。开发者本地如需运行该集成测试，请先启动 pgvector PostgreSQL，并设置 `TEST_DATABASE_URL=postgresql+asyncpg://...`；未设置时该集成测试会跳过，普通单元测试仍可运行。评测数据集标注规范见 `docs/evaluation/retrieval-dataset.md`。

## 知识来源治理与版本规则

知识文档导入时记录 source_type、authority、owner、source_uri、trust_level、verified_at、valid_from、valid_to、version_no 和 supersedes_document_id。新导入文档默认进入 REVIEW；管理员通过 lifecycle API 显式发布后才参与常规检索；发布新版本时，同一租户、领域和 source_uri 下其他已发布版本会在同一事务中自动标记为 EXPIRED；生命周期变更记录写入 `knowledge.document_lifecycle_history`。DRAFT、REVIEW、EXPIRED、REVOKED 文档不会被正常 RAG 检索；PUBLISHED 文档还必须处于 valid_from / valid_to 有效期内。历史文档迁移后默认 PUBLISHED，以保持既有知识检索兼容，建议按来源逐步补充可信度元数据并复核。

生命周期变更写入 knowledge.document_lifecycle_history，记录变更前后状态、操作者和时间。检索结果携带 document_id、chunk_id、source_name、source_type、authority、owner、source_uri、trust_level、verified_at、version_no、validity 和 supersedes_document_id，供回答层展示引用和审计追踪。trust_level 当前用于来源分类和可解释性，不作为相关性分数的乘数，避免未经校准的信任分数压过语义相关性。系统目前不自动裁决两个已发布来源之间的政策冲突；遇到版本冲突时，上层回答策略应要求澄清或返回 INSUFFICIENT，不能让模型自行猜测。

## 当前明确边界

1. LLM 未配置、MCP Server 未启用或连接失败时明确报错，不模拟成功。
2. **所有有副作用的 Tool 当前默认拒绝执行**。在持久化幂等键、审批/确认、二次权限校验和补偿机制完成前，不开放报价创建、预约、工单提交、退款等写操作。
3. Skill 与 Knowledge 检索支持 FTS + Dense Vector + RRF，并已提供可选 Cohere-compatible Reranker。Reranker 未配置或调用失败时回退到 RRF。已提供 Recall@K、MRR@K、NDCG@K 评测指标计算模块；真实评测仍需业务人员标注查询-相关文档/Skill 数据集，并在目标数据库上执行检索评测。
4. Knowledge ingestion 当前接收纯文本；PDF/Office 解析、OCR、文档版本审批、分段策略评测仍需接入正式 ingestion pipeline。
5. Workflow 提供持久化实例和通用状态转换；销售、试驾、保养、维修、退款等业务专属状态机及真实 DMS/CRM/ERP 适配器，必须按系统所有者提供的接口合同实施。
6. MCP 管理接口允许管理员注册 endpoint。生产必须配置网络出口 allowlist、DNS/IP 防护和凭据注入，避免 SSRF；当前 HTTP Client 尚未接入 OAuth/Secret Manager。
7. 生产部署还需补充速率限制、密钥管理、备份、监控、数据保留策略和安全测试。


## 检索排序与评测

检索采用两阶段排序：第一阶段由 FTS 与向量检索分别召回候选并通过 RRF 融合；第二阶段可选调用 Cohere v2-compatible `POST /rerank`，对候选文本按当前 query 重新评分。Knowledge 精排文本包含标题、领域和 chunk 内容；Skill 精排文本包含名称、描述和关键词。候选池默认最多为最终 Top-K 的 4 倍（至少 20、最多 120），最终结果仍受请求 limit 限制。Reranker 不可用时自动回退到 RRF，不会阻断知识查询。

评测模块位于 `app/retrieval/evaluation.py`，支持二元相关性标注下的 Recall@K、MRR@K、NDCG@K 和数据集宏平均。评测数据应由业务/售后专家标注，每条样本至少包含 query、domain 和 relevant chunk/skill IDs；请分别建立车辆技术、售后SOP、质保政策、销售政策等领域数据集，按领域统计，避免总体均值掩盖关键领域退化。当前提供的是指标计算与测试，不代表已经拥有真实标注集或已测得线上准确率。
