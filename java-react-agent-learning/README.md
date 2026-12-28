# Agent 工程学院（Java + React）

一个通过真实应用逐步学习企业级 AI Agent 工程实践的项目。项目按阶段演进：每个阶段先实现可运行功能，再通过页面、执行轨迹、代码注释和课程内容解释背后的知识点。

> 当前工作分支：`java-react-agent-learning`。原有仓库中的 Python 实现保持不动；本项目位于 `java-react-agent-learning/` 子目录。

## 技术路线

| 层 | 技术 | 职责 |
|---|---|---|
| 前端 | React 19、TypeScript、Vite、Ant Design | 学习总览、课程、Agent 对话、Workflow、知识库与监控页面 |
| 后端 | Java 21、Spring Boot 3.5.x | API、业务分层、配置、异常处理 |
| Agent 编排 | LangGraph4j 1.9.x | StateGraph、Node、Edge、条件路由、Checkpoint |
| 模型接入 | Spring AI 1.1.x | Chat Model、Embedding、Tool Calling、流式响应 |
| 数据访问 | MyBatis XML Mapper | 所有关系型数据库 SQL 独立存放在 Mapper XML |
| 主数据库 | PostgreSQL 16 | 课程、会话、任务、工具、审计与工作流数据 |
| 后续基础设施 | Redis、Milvus、RabbitMQ、OpenTelemetry | 缓存/短期状态、向量检索、异步任务、可观测性 |
| 文档处理 | LlamaIndex 生态 / LlamaParse API | 文档解析与知识工程；Java 端负责调用服务并编排 RAG Pipeline |

LlamaIndex 的主要开源框架能力以 Python/TypeScript 生态为主。本项目不会把它描述成完整的 Java 原生框架；Java 服务将通过受支持的 API/服务接入文档解析能力，并在 Java 中实现后续知识检索与 Agent 集成。

## 当前已实现

- React 学习总览页面：从 Java 后端 API 加载课程模块。
- 课程详情页面：学习目标、核心概念、执行流程、代码示例和面试回答。
- Spring Boot REST API：课程列表、课程详情、健康检查。
- LangGraph4j 基础 Graph：三个 Node、共享 State、执行轨迹和 React 实验页面。
- MyBatis：SQL 全部放在 `backend/src/main/resources/mapper/*.xml`。
- PostgreSQL：课程与课程内容表、可重复执行的初始化数据。
- Docker Compose：启动 PostgreSQL 并自动初始化表和种子数据。

## 本地启动

前置条件：JDK 21、Maven 3.9+、Node.js 22+、Docker Compose。

1. 启动数据库：

```bash
docker compose up -d postgres
```

2. 启动 Java 后端：

```bash
cd backend
mvn spring-boot:run
```

3. 启动 React 前端（新终端）：

```bash
cd frontend
npm install
npm run dev
```

前端地址：`http://localhost:5173`；后端健康检查：`http://localhost:8080/api/health`。

## 代码规范

- Controller 只负责 HTTP 输入输出，不承载业务规则。
- Service 承载业务逻辑，通过构造器注入依赖。
- Mapper 只定义数据访问接口，SQL 放 XML，禁止在 Service/Controller 拼接 SQL。
- API 使用专用 DTO/模型，不把数据库访问对象与前端状态混为一谈。
- 参数校验、统一异常处理、日志脱敏、超时和执行预算会随相应阶段加入。
- 所有关键流程提供中文注释与配套课程说明，避免为了注释而重复描述显而易见的代码。

## 学习阶段

1. Agent Runtime 与 LangGraph4j：State、Node、Edge、Planner/Router、Tool Calling、执行预算。
2. 可靠性工程：Timeout、Retry、Backoff、Idempotency、Circuit Breaker、异常分类。
3. Context Engineering：短期/长期记忆、摘要、Token Budget、长对话上下文选择。
4. RAG 与 LlamaIndex：文档解析、Chunk、Embedding、Hybrid Search、Rerank、检索评估。
5. Workflow：Checkpoint、暂停/恢复、人工介入、Saga 与补偿。
6. 安全治理：RBAC/ABAC、租户隔离、Prompt Injection、Tool allowlist、审计。
7. 生产运维：Tracing、Metrics、Logs、质量评测、成本与部署。

## 当前边界

当前版本是学习平台第一阶段，不代表完整 Agent Runtime、RAG、Workflow 或生产部署已经完成。LangGraph4j 页面演示的是确定性图流程，不会伪装成真实模型问答。后续阶段会逐步加入真实模型、工具、持久化状态、知识检索、权限与可靠性机制。
