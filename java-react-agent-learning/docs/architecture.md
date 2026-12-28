# 系统架构（持续演进）

## 第一阶段请求链路

```mermaid
flowchart LR
    Browser[React Browser] -->|GET /api/learning/modules| Controller[Spring MVC Controller]
    Controller --> Service[LearningModuleService]
    Service --> Mapper[MyBatis Mapper Interface]
    Mapper --> XML[Mapper XML SQL]
    XML --> DB[(PostgreSQL)]
    Controller --> Browser
```

## 目标 Agent 请求链路

```mermaid
flowchart TD
    UI[React Agent Chat] --> API[Spring Boot API]
    API --> AUTH[身份/租户/权限校验]
    AUTH --> CTX[Context Builder]
    CTX --> GRAPH[LangGraph4j StateGraph]
    GRAPH --> PLAN[Planner / LLM]
    PLAN --> ROUTE{是否调用工具?}
    ROUTE -->|是| POLICY[Tool 权限与参数校验]
    POLICY --> TOOL[Tool Executor / MCP Client]
    TOOL --> OBS[结果与审计写回 State]
    OBS --> GRAPH
    ROUTE -->|否| ANSWER[Answer Synthesizer]
    ANSWER --> STORE[(PostgreSQL / Redis)]
    ANSWER --> UI
```

## 分层边界

- `controller`：协议层，做参数校验与响应封装。
- `service`：业务用例与事务边界。
- `mapper` + `resources/mapper`：MyBatis 数据访问和 SQL。
- `agent`：LangGraph4j 图定义、State、节点、路由与运行策略。
- `tool`（后续阶段）：受控工具注册、Schema 校验、权限、幂等与执行。
- `knowledge`（后续阶段）：文档解析、分块、Embedding、混合检索和引用溯源。
- `workflow`（后续阶段）：可恢复任务、Checkpoint、人工任务、Saga 补偿。


## 会话上下文与摘要

```mermaid
flowchart TD
    Request[新一轮用户输入] --> Persist[PostgreSQL 持久化用户消息]
    Persist --> Cache{Redis 短期上下文缓存命中?}
    Cache -->|是| Recent[读取最近上下文]
    Cache -->|否| History[从 PostgreSQL 读取最近消息]
    History --> Recent
    Recent --> Summary[读取 PostgreSQL 增量摘要]
    Summary --> Budget[按消息数和字符预算裁剪]
    Budget --> Graph[LangGraph4j / LLM]
    Graph --> Assistant[持久化助手消息]
    Assistant --> Summarize{历史是否超过保留窗口?}
    Summarize -->|是| Incremental[只摘要尚未摘要的旧消息]
    Incremental --> SummaryDB[(Conversation Summary)]
    Summarize -->|否| CacheUpdate[更新 Redis TTL 缓存]
    SummaryDB --> CacheUpdate
```

PostgreSQL 保存完整对话事实，Redis 只是可失效的短期缓存。摘要记录保存已覆盖的最后一条消息 ID，避免重复摘要；每次请求仍受上下文预算限制。

## SSE 流式对话

```mermaid
sequenceDiagram
    participant UI as React
    participant API as Spring Boot SSE
    participant Chat as AgentChatService
    participant Graph as LangGraph4j
    participant LLM as Spring AI Chat Model
    UI->>API: POST /api/agent/chat/stream
    API-->>UI: event: status
    API->>Chat: 异步启动对话
    Chat->>Graph: execute(message, context, tokenConsumer)
    Graph->>LLM: stream model response
    loop 每个 token
        LLM-->>Graph: token chunk
        Graph-->>API: Consumer.accept(chunk)
        API-->>UI: event: token
    end
    Graph-->>Chat: final state + execution trace
    Chat-->>API: ChatTurnResult
    API-->>UI: event: trace / done
```

流式输出不自动重放已经发送的 token，因为重复输出可能造成用户看到重复内容；断开连接后在下一次 token 回调时取消模型流。

## 长任务、Checkpoint 与 Saga

```mermaid
stateDiagram-v2
    [*] --> PENDING
    PENDING --> RUNNING: start
    RUNNING --> PAUSED: pause
    PAUSED --> RUNNING: resume
    RUNNING --> WAITING_APPROVAL: request approval
    WAITING_APPROVAL --> RUNNING: approve
    WAITING_APPROVAL --> CANCELLED: reject
    RUNNING --> SUCCEEDED: all steps completed
    RUNNING --> FAILED: step failed
    FAILED --> RUNNING: retry with new attempt ID
    PENDING --> CANCELLED: cancel
    RUNNING --> CANCELLED: cancel
```

Worker 每次只领取一个步骤，领取时通过 PostgreSQL 行锁和过期 Lease 防止多个实例同时执行同一任务。每个步骤开始前写入 STARTED Checkpoint，完成后写入 COMPLETED。副作用使用 Checkpoint 中保存的 attempt ID 生成幂等键：

- 进程崩溃后，STARTED 步骤沿用原 attempt ID，避免重复创建副作用。
- 明确失败后，Worker 执行 Saga 补偿并写入 FAILED Checkpoint。
- 人工重试时创建新 attempt ID，不复用已经补偿的旧副作用。
- 人工审批通过后将任务重新置为 RUNNING，由 Worker 继续处理。

## RAG 文档与检索

```mermaid
flowchart TD
    Upload[文档上传] --> Parser{文件类型}
    Parser -->|TXT / MD| Local[本地 UTF-8 解析]
    Parser -->|PDF / DOCX / PPTX| LlamaParse[LlamaParse API]
    Local --> Clean[清洗与 Chunk]
    LlamaParse --> Clean
    Clean --> PG[(PostgreSQL 文档与 Chunk 元数据)]
    Clean --> Embed[Spring AI Embedding]
    Embed --> Milvus[(Milvus)]
    Query[用户检索问题] --> Keyword[PostgreSQL 关键词检索]
    Query --> Vector[Milvus 向量检索]
    Keyword --> RRF[Reciprocal Rank Fusion]
    Vector --> RRF
    RRF --> Context[相关片段加入 Agent Context]
```

Milvus 关闭时退化为 PostgreSQL 关键词检索；当前使用 RRF 合并候选结果，尚未加入专用 Cross-Encoder Reranker。

## 生产安全边界

- 当前内置工具为只读工具；外部 MCP 工具默认拒绝暴露，只有显式 allowlist 中的工具才提供给模型。
- 用户输入、RAG 文档和工具输出均视为不可信数据。
- 生产部署仍需接入企业身份认证、租户隔离、RBAC / ABAC、密钥管理、敏感信息过滤和完整审计。
