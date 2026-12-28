# Agent 工程学院（Java + React）

通过一个真实的企业级 Agent 应用，逐步学习 Agent Runtime、LangGraph4j、可靠性、上下文工程、RAG、MCP、长任务、安全、可观测性与评估。

> 开发分支：`java-react-agent-learning`。本项目位于仓库的 `java-react-agent-learning/` 子目录，不覆盖仓库原有项目。

## 技术栈

| 层 | 技术 | 职责 |
|---|---|---|
| 前端 | React 19、TypeScript、Vite、Ant Design | 学习总览、Agent 对话、Graph 实验、知识库、任务、监控、评估 |
| 后端 | Java 21、Spring Boot 3.5.x | REST API、业务分层、配置和异常处理 |
| Agent 编排 | LangGraph4j 1.9.x | StateGraph、Node、Edge、执行状态和轨迹 |
| 模型接入 | Spring AI 1.1.x | Chat Model、Embedding、Tool Calling |
| 工具协议 | Spring AI MCP Client | 可选 Streamable HTTP MCP Server 连接 |
| 数据访问 | MyBatis XML | 业务 SQL 全部独立放在 Mapper XML |
| 持久化 | PostgreSQL 16 | 课程、会话、消息、任务、审批、文档和 Chunk |
| 短期上下文 | Redis 7 | 有 TTL 的最近会话上下文缓存；PostgreSQL 是事实来源 |
| 向量检索 | Milvus 2.6 + Java SDK | 可选 Embedding、向量索引和语义检索 |
| 文档解析 | LlamaParse API | 可选 PDF / DOCX / PPTX 解析 |
| 可靠性 | Resilience4j + 有界线程池 | 瞬时错误重试、熔断、并发限制、超时和队列上限 |

**LlamaIndex 说明：** LlamaIndex 的主流开源框架能力以 Python / TypeScript 生态为主。本项目没有把它包装成 Java 原生框架；Java 端直接通过 LlamaParse API 使用文档解析能力，并在 Java 中实现 Chunk、Embedding、Milvus 检索和 Agent 集成。

## 已实现功能

### 学习与 Agent Runtime
- 8 个学习模块，均有第一版课程内容、学习目标、关键概念、执行流程、代码示例和面试题。
- LangGraph4j Graph 实验页面展示节点执行轨迹。
- 真实模型执行链路：输入校验 → 上下文准备 → 模型与工具执行 → 结束。
- 对话支持 POST + SSE Token 流式输出；客户端断开后会在下一次 Token 回调时中止流，且不自动重放已经发送给浏览器的部分内容。
- SSE 发送独立的安全执行轨迹事件（节点名称与状态），不暴露模型内部隐式推理。
- 模型未配置时应用仍可启动；对话 API 返回明确的服务未启用错误，不会伪造模型回答。
- 内置只读知识解释和知识库检索工具；工具不会执行任意 SQL、Shell 或代码。
- 外部 MCP Tools 默认拒绝暴露；必须显式配置 `MCP_TOOL_ALLOWLIST`，模型才会看到 allowlist 中的工具。

### 会话与可靠性
- PostgreSQL 保存完整会话与消息历史。
- Redis 缓存最近上下文，TTL 12 小时；Redis 不可用时回退到 PostgreSQL。
- 超过最近 24 条消息后，会对更早消息做增量摘要；摘要与最后纳入摘要的消息 ID 持久化到 PostgreSQL。
- 每次摘要更新都会在事务中保存不可变版本历史；对话页可查看每个版本的摘要内容和覆盖到的消息 ID。
- 每次模型请求只取有界上下文（最多 24 条消息、18,000 字符），并拼接长期摘要；摘要失败时保留上一版摘要。
- 模型请求使用固定大小线程池、有界队列和 45 秒超时。
- Resilience4j 对网络瞬态错误最多尝试两次，并通过 Circuit Breaker 保护下游。
- 用户消息先持久化；模型失败不会丢失原始用户输入。

### RAG 与文档知识库
- TXT / Markdown 本地解析。
- PDF / DOCX / PPTX 通过 LlamaParse API 解析（需要 `LLAMA_CLOUD_API_KEY`）。
- 首次初始化会在 `engineering-notes` 知识库写入 5 篇入门文档，Agent RAG 工具和检索评估无需先上传文件即可演示。
- 文本清洗、重叠 Chunk、文档元数据和 Chunk 通过 MyBatis / PostgreSQL 保存。
- 可选 Milvus 向量索引与语义检索（需要 Embedding API Key 和 Milvus 服务）。
- Agent 检索工具将 PostgreSQL 关键词结果与 Milvus 向量结果通过 Reciprocal Rank Fusion（RRF）融合；当前尚未接入专用 Cross-Encoder Reranker。
- 向量功能关闭时使用 PostgreSQL 分词关键词检索，不会把关键词检索冒充向量检索。
- 删除文档时同步清理对应向量记录。
- 提供单条检索评估和版本化 Golden Dataset v1；可查看每条用例 Expected Term Recall 与整体平均 Recall。该指标是可复现的关键词覆盖基线，不等同于完整语义质量评估。

### 长任务与审批
- PostgreSQL 持久化任务状态、每一步 Checkpoint、演示副作用和补偿记录。
- 有界异步 Worker 逐步执行 `prepare_context`、`execute_task`、`finalize_task` 三个步骤。
- Checkpoint 保存每个步骤的 attempt ID：进程异常退出后重用同一个 ID 保证副作用幂等；人工重试时创建新 attempt ID，避免复用已补偿的旧副作用。
- 支持创建、启动、暂停、恢复、请求审批、批准、拒绝、重试、完成、失败和取消。
- 应用启动时会重新调度仍处于 RUNNING 的任务，并跳过已完成 Checkpoint。
- 任务描述可加入 `[reserve:SKU-001:2]` 创建可撤销的库存预留；加入 `[simulate-failure]` 可触发一次失败，Worker 会释放已预留库存并记录 Saga 补偿，重试后可继续完成。副作用使用唯一幂等键。
- 这里的副作用是 PostgreSQL 演示记录，不是实际订单或付款操作；生产系统需要为每个真实外部副作用定义独立补偿器、幂等键和失败告警。

### 运行监控
- 展示模型是否可用、熔断状态、活跃请求数、队列长度、MCP / Milvus / LlamaParse 配置状态。
- Actuator 暴露 health、info、metrics。
- 可选 Micrometer Tracing + OpenTelemetry OTLP 导出；已在 HTTP 请求、模型调用、RAG 检索和后台任务步骤创建 Observation，可通过 Jaeger 查看 Trace。
- 读取模型供应商返回的 Usage，累计输入 / 输出 Token；可配置每百万 Token 输入 / 输出价格，显示预估 USD 费用。单价默认为 0，必须按实际供应商与模型价格配置。
## 本地启动

前置条件：JDK 21、Maven 3.9+、Node.js 22+、Docker Compose。

### Docker 一键启动完整前后端

在 `java-react-agent-learning/` 目录执行：

```bash
cp .env.example .env
# 如需启用聊天模型：填写 LLM_API_KEY，并将 SPRING_AI_MODEL_CHAT 改为 openai。
# 如需启用 OpenAI Embedding：将 SPRING_AI_MODEL_EMBEDDING 改为 openai。
docker compose --profile app up --build -d
```

- React 页面：`http://localhost:5173`
- Java API：`http://localhost:8080`
- PostgreSQL 和 Redis 会一并启动，首次创建数据卷时自动初始化 schema 与 seed。
- 关闭：`docker compose --profile app down`

需要查看 HTTP 分布式 Trace 时，在 `.env` 中设置 `OTEL_TRACING_ENABLED=true`，并启用 Jaeger：

```bash
docker compose --profile app --profile observability up --build -d
```

Jaeger UI：`http://localhost:16686`。当前自动采集 HTTP 请求 Trace；模型 / Tool / RAG 的细粒度 Span 和 Token 成本指标仍需继续扩展。

需要启用 Milvus 向量检索时，先在 `.env` 中配置 Embedding Key 和 `AGENT_RAG_VECTOR_ENABLED=true`。建议先启动向量依赖，确认 Milvus 完成启动后，再启动应用服务：

```bash
docker compose --profile vector up -d
docker compose logs -f milvus
# 等待 Milvus standalone 完成启动后，再执行：
docker compose --profile app up --build -d
```



### 1. 启动 PostgreSQL 和 Redis

在 `java-react-agent-learning/` 目录执行：

```bash
docker compose up -d postgres redis
```

可选：需要 Milvus 向量检索时启动向量服务：

```bash
docker compose --profile vector up -d
```

### 2. 启动 Java 后端

```bash
cd backend
mvn spring-boot:run
```

默认不启用 Chat Model 和 Embedding，因此不配置密钥也可以使用课程、任务状态、PostgreSQL 文本知识库等功能。

需要启用真实模型对话时，设置环境变量后启动：

```bash
export LLM_API_KEY=your-api-key
export SPRING_AI_MODEL_CHAT=openai
export LLM_MODEL=gpt-4.1-mini
mvn spring-boot:run
```

需要启用 LlamaParse 文档解析：

```bash
export LLAMA_CLOUD_API_KEY=your-llama-cloud-api-key
```

需要启用 Milvus 语义检索：

```bash
export SPRING_AI_MODEL_EMBEDDING=openai
export AGENT_RAG_VECTOR_ENABLED=true
export MILVUS_URI=http://localhost:19530
export MILVUS_TOKEN=root:Milvus
```

需要连接 MCP Streamable HTTP Server：

```bash
export MCP_CLIENT_ENABLED=true
export MCP_SERVER_URL=http://localhost:8090
# Default deny: only names listed here are exposed to the model.
export MCP_TOOL_ALLOWLIST=search_docs,lookup_policy
```

不要把任何真实 API Key 或生产密码提交到 GitHub。可参考项目根目录的 `.env.example`。

### 3. 启动 React 前端

新开终端：

```bash
cd frontend
npm install
npm run dev
```

- 前端：`http://localhost:5173`
- 后端健康检查：`http://localhost:8080/actuator/health`

> PostgreSQL 的初始化 SQL 仅在 Docker 数据卷首次创建时自动执行。已有数据卷不会自动重新执行 schema / seed；升级数据库结构时请使用正式迁移脚本，不要为了更新表结构直接删除含有重要数据的数据卷。

## 主要 API

| Method | Endpoint | 用途 |
|---|---|---|
| POST | `/api/agent/chat` | LangGraph4j Agent 普通对话 |
| POST | `/api/agent/chat/stream` | LangGraph4j Agent SSE 流式对话 |
| GET | `/api/agent/conversations/{id}/messages` | 读取会话消息 |
| GET | `/api/agent/conversations/{id}/summary-history` | 持久化摘要版本历史 |
| POST | `/api/agent/graph-demo` | 确定性 Graph 教学演示 |
| GET | `/api/tasks` | 任务列表 |
| POST | `/api/tasks` | 创建任务 |
| POST | `/api/tasks/{id}/actions/{action}` | 任务状态转换 |
| GET | `/api/tasks/{id}/saga/effects` | 查询任务副作用 |
| GET | `/api/tasks/{id}/saga/compensations` | 查询补偿记录 |
| POST | `/api/tasks/{id}/saga/inventory-reservations` | 幂等库存预留演示 |
| POST | `/api/tasks/{id}/saga/effects/{effectId}/compensate` | 人工执行 Saga 补偿（仅 FAILED 任务） |
| GET | `/api/tasks/{id}/checkpoints` | 查看任务执行 Checkpoint |
| POST | `/api/knowledge/{baseId}/documents` | 上传文档 |
| GET | `/api/knowledge/{baseId}/documents` | 文档列表 |
| GET | `/api/knowledge/{baseId}/search?q=...` | 关键词检索 |
| DELETE | `/api/knowledge/{baseId}/documents/{id}` | 删除文档 |
| POST | `/api/evaluation/retrieval/{baseId}` | 单条检索覆盖率评估 |
| GET | `/api/evaluation/golden/{baseId}/{version}` | 运行指定版本 Golden Dataset |
| GET | `/api/runtime/overview` | Runtime 运行概览 |
| GET | `/api/runtime/tools` | 本地 Tool 目录与 MCP 配置状态 |

## Java 代码规范

- Controller 只处理 HTTP 输入输出与参数校验。
- Service 承载业务规则和事务边界，依赖通过构造器注入。
- Mapper 只定义接口，SQL 全部放在 `backend/src/main/resources/mapper/*.xml`。
- 使用 DTO / record 明确 API 数据结构，不直接将数据库实体作为写入请求。
- 关键流程提供中文注释，解释设计原因和边界。
- 外部网络调用不应长时间占用数据库事务。
- 模型生成的工具调用始终视为不可信输入；权限与业务校验必须在服务端完成。

## 尚待继续建设的生产级能力

1. Tool 调用开始 / 结束 / 参数摘要 / 错误事件的细粒度 SSE 推送；浏览器取消和服务端流式取消传播已实现。
2. 长期记忆的语义检索、摘要版本差异比较、摘要质量评估和人工纠正（当前已持久化并展示版本历史）。
3. Cross-Encoder Reranker、文档页码级引用定位，以及 Precision@K / MRR / nDCG / Faithfulness 等更完整的 RAG 质量指标（当前已有 Golden Dataset v1 与基础 Recall）。
4. MCP Tool Schema 动态管理、按用户 / 租户授权和完整调用审计（当前已有只读目录、默认拒绝 allowlist）。
5. 多实例 Worker 故障演练、跨服务 Saga 补偿、人工介入超时策略和故障注入测试（当前已有数据库租约续期、Checkpoint 和演示补偿）。
6. 完整身份认证、RBAC / ABAC、租户隔离、Prompt Injection 防护与敏感信息过滤。
7. Tool 调用细粒度 Span、按会话 / 用户维度的 Token 与成本归因、质量评估和生产告警（当前已支持进程内 Token 累计与可配置单价估算；实例重启后计数器清零）。
8. 更完整的端到端测试、生产环境密钥管理、镜像扫描和部署编排。

## CI

GitHub Actions 执行 PostgreSQL schema / seed 初始化、Java 21 的 `mvn verify`、React TypeScript / Vite 构建、Docker Compose 配置检查，以及 Java / React 容器镜像构建。只有对应工作流全部通过后，才能将完整构建标记为通过。


<!-- CI trigger: documentation synchronized with the current implementation. -->
