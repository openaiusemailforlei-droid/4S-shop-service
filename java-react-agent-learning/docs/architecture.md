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
