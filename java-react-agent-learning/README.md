# Agent 工程学院（Java + React）

这是一个通过真实应用逐步学习企业级 AI Agent 工程实践的项目。每个阶段都遵循“先做出功能，再从页面追踪代码和架构”的方式。

> 开发分支：`java-react-agent-learning`。项目独立放在本仓库的 `java-react-agent-learning/` 目录，不覆盖仓库原有项目。

## 技术栈

| 层 | 技术 | 当前用途 |
|---|---|---|
| 前端 | React 19、TypeScript、Vite、Ant Design | 学习总览、Graph 实验、Agent 对话、任务审批、知识库 |
| 后端 | Java 21、Spring Boot 3.5.x | REST API、业务分层、配置与异常处理 |
| Agent 编排 | LangGraph4j 1.9.x | StateGraph、Node、Edge、真实模型执行节点 |
| 模型接入 | Spring AI 1.1.x | Chat Model、Tool Calling |
| 数据访问 | MyBatis XML | 所有业务 SQL 独立放在 Mapper XML |
| 主数据库 | PostgreSQL 16 | 课程、会话、消息、任务、审批、知识文档和 Chunk |
| 可靠性 | Resilience4j | 模型调用重试、熔断；应用层有并发限制和请求超时 |
| 知识工程 | LlamaIndex / LlamaParse（规划接入） | 复杂文档解析服务；Java 端编排知识管线 |
| 后续基础设施 | Redis、Milvus、RabbitMQ、OpenTelemetry | 会话缓存、向量检索、异步任务和可观测性 |

LlamaIndex 的主要开源框架能力以 Python/TypeScript 生态为主。本项目不会将其描述成完整的 Java 原生框架。当前 Java 版本已实现文本入库和关键词检索；后续通过 LlamaParse 服务解析复杂文档，并在 Java 端完成 Embedding、Milvus 向量检索、混合检索与 Rerank。

## 当前已实现

### 1. 学习平台
- React 学习总览和课程详情。
- 学习模块从 Spring Boot API 加载，课程内容来自 PostgreSQL。
- 每个课程包含学习目标、概念、流程、代码示例和面试题。

### 2. Agent Runtime
- LangGraph4j 确定性 Graph 演示：输入校验、状态更新、执行轨迹。
- 真实模型执行 Graph：输入校验 → 上下文准备 → 模型与工具执行 → 结束。
- Spring AI ChatClient 负责模型调用；白名单工具提供 Agent 工程知识说明和知识库检索。
- 前端展示本次 Graph 执行轨迹。
- 没有配置模型时，应用仍可启动；调用对话 API 会返回明确的服务未启用错误，不会伪造模型回答。

### 3. 会话与上下文
- PostgreSQL 保存会话和完整消息历史。
- 每次模型调用最多选取最近 24 条消息，并受 18,000 字符预算限制。
- 前端保存最近会话 ID，并在刷新后恢复历史。
- 模型调用不包在数据库事务中，避免长时间占用数据库连接；用户消息先落库，模型失败时仍可追踪原始请求。

### 4. 可靠性基础
- 模型请求使用固定大小线程池和有界队列。
- 单次模型请求 45 秒超时，队列满时快速拒绝。
- Resilience4j 对网络瞬态错误最多尝试两次，并使用 Circuit Breaker。
- 当前工具仅提供只读知识检索与知识解释；没有将写操作暴露给模型。
- 注意：Java Future 超时后会发出线程中断请求，但第三方 HTTP 客户端是否立即停止底层网络请求仍取决于其实现；生产环境还应配置底层 HTTP connect/read timeout。

### 5. 知识库
- 支持 TXT / Markdown 上传，2 MB 大小限制。
- 按字符窗口切分并保留 Chunk overlap。
- 文档元数据和 Chunk 使用 MyBatis XML 持久化到 PostgreSQL。
- 支持关键词检索、文档列表和删除。
- 当前检索是 PostgreSQL ILIKE 关键词检索，**不是向量检索或 Hybrid Search**。
- PDF / Office、LlamaParse、Embedding、Milvus 和 Reranker 尚待接入。

### 6. 长任务与人工审批
- 任务状态保存在 PostgreSQL。
- 支持创建、启动、暂停、恢复、请求审批、批准、拒绝、重试、完成、失败和取消。
- Service 校验状态机，SQL 使用预期旧状态更新，避免并发状态覆盖。
- 当前实现的是持久化状态管理演示，不是已经具备 Checkpoint 的后台任务执行引擎；任务调度、进程重启恢复、Saga 补偿仍需继续建设。

## 本地启动

前置条件：JDK 21、Maven 3.9+、Node.js 22+、Docker Compose。

### 1. 启动 PostgreSQL

在项目目录执行：

```bash
docker compose up -d postgres
```

### 2. 启动 Java 后端

```bash
cd backend
mvn spring-boot:run
```

默认不启用 LLM，因此不配置密钥也可以启动数据库 API、课程、任务与知识库功能。

如需真实模型对话，在环境变量中设置：

```bash
LLM_API_KEY=你的模型API密钥
SPRING_AI_MODEL_CHAT=openai
AGENT_MODEL_ENABLED=true
LLM_MODEL=gpt-4.1-mini
```

同时可设置 `LLM_BASE_URL` 指向兼容 OpenAI API 的服务地址。不要把真实 API Key 提交到 GitHub。

### 3. 启动 React 前端

```bash
cd frontend
npm install
npm run dev
```

- 前端：`http://localhost:5173`
- 后端健康检查：`http://localhost:8080/actuator/health`

## 主要 API

| Method | Endpoint | 说明 |
|---|---|---|
| POST | `/api/agent/chat` | 通过 LangGraph4j 执行一轮对话 |
| GET | `/api/agent/conversations/{id}/messages` | 读取持久化消息 |
| POST | `/api/tasks` | 创建长任务 |
| GET | `/api/tasks` | 查询任务 |
| POST | `/api/tasks/{id}/actions/{action}` | 执行状态转换 |
| POST | `/api/knowledge/{baseId}/documents` | 上传 TXT / MD |
| GET | `/api/knowledge/{baseId}/documents` | 查询文档 |
| GET | `/api/knowledge/{baseId}/search?q=...` | 关键词检索 |
| DELETE | `/api/knowledge/{baseId}/documents/{id}` | 删除文档 |

## 代码规范

- Controller 只处理 HTTP 输入输出和参数校验。
- Service 承载业务规则与事务边界，依赖通过构造器注入。
- Mapper 只声明接口，SQL 放在 `backend/src/main/resources/mapper/*.xml`。
- 使用 DTO / record 明确 API 数据结构，不直接暴露 Mapper 实体作为输入。
- 关键业务流程添加中文注释；注释解释设计原因，不重复代码本身。
- 外部模型调用不应长时间占用数据库事务。
- 模型工具采用 allowlist；不能让模型直接执行任意 SQL、Shell 或代码。

## 尚待完成的生产级模块

1. SSE 流式响应、取消请求和工具事件展示。
2. Redis 短期会话状态、摘要记忆和长期记忆检索。
3. LlamaParse 文档解析服务、Embedding、Milvus 向量库、Hybrid Search、Reranker 与 RAG 评估。
4. MCP Client、工具 Schema 注册、工具级 RBAC/ABAC、租户隔离和审计。
5. LangGraph4j Checkpoint、任务 Worker、暂停恢复、人工任务、Saga 补偿和重启恢复。
6. 完整身份认证、权限管理、Prompt Injection 防护和敏感数据过滤。
7. OpenTelemetry Trace、Metrics、成本统计、Golden Dataset 和 Agent 质量评估。
8. 集成测试、容器化全栈部署和生产环境配置。

## CI

GitHub Actions 会分别执行 Java 21 的 `mvn verify` 和 React 的 TypeScript/Vite 构建。代码只有在 CI 实际通过后才能标记为构建通过。
