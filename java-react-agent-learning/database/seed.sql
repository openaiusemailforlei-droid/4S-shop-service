INSERT INTO learning_module
(code, title, category, summary, difficulty, estimated_minutes, sort_order)
VALUES
('agent-runtime', 'Agent Runtime：智能体运行时', 'Agent 基础', '理解 Agent 执行循环、状态、Planner、Router、Tool Calling 与执行预算。', '入门', 90, 10),
('langgraph4j', 'LangGraph4j：图编排与状态流转', '编排框架', '通过 StateGraph、Node、Edge 和共享 State 构建可控的 Agent 工作流。', '进阶', 120, 20),
('reliability', '可靠性工程：超时、重试与幂等', '生产工程', '掌握 Timeout、Retry、Backoff、Idempotency、Circuit Breaker 和死循环保护。', '进阶', 120, 30),
('context-engineering', 'Context Engineering：上下文工程', '记忆与上下文', '理解短期记忆、长期记忆、摘要、Token Budget 和超长会话管理。', '进阶', 120, 40),
('rag', 'RAG 与 LlamaIndex 知识工程', '知识检索', '学习文档解析、Chunk、Embedding、Hybrid Search、Rerank 与检索评估。', '进阶', 150, 50),
('workflow', '长任务 Workflow、Checkpoint 与人工介入', '工作流', '学习任务持久化、暂停恢复、人工审批、Saga 与补偿事务。', '高级', 150, 60),
('security', 'Agent 安全：权限、租户隔离与审计', '安全治理', '掌握工具权限、Prompt Injection 防护、租户边界和审计。', '高级', 120, 70),
('observability', '可观测性、评估与成本治理', '运维评估', '学习 Trace、指标、日志、Golden Dataset、质量评估和 Token 成本分析。', '高级', 150, 80)
ON CONFLICT (code) DO UPDATE SET
    title = EXCLUDED.title, category = EXCLUDED.category, summary = EXCLUDED.summary,
    difficulty = EXCLUDED.difficulty, estimated_minutes = EXCLUDED.estimated_minutes,
    sort_order = EXCLUDED.sort_order, enabled = TRUE;

INSERT INTO learning_lesson
(module_code, lesson_title, learning_objectives, key_concepts, execution_flow,
 code_example, interview_question, interview_answer)
VALUES
('agent-runtime', 'Agent Runtime 第 1 课：Agent 到底是什么？',
 '理解普通问答与 Agent 的区别；能够说明 Agent Runtime 的核心职责；知道为什么企业级 Agent 需要执行预算和工具权限。',
 'Agent：能够围绕目标进行多步决策与行动的软件系统。\nLLM：负责理解输入、生成决策或内容，不负责直接访问企业系统。\nTool：由应用程序提供的受控能力，例如查询客户、读取库存或创建工单。\nRuntime：负责组织模型调用、工具执行、状态保存、权限检查、超时和异常处理的运行环境。',
 '1. 用户提交目标。\n2. Runtime 建立本次运行上下文和执行预算。\n3. Planner/LLM 判断下一步是直接回答还是调用工具。\n4. Runtime 校验工具权限和参数。\n5. Tool 执行并返回结构化结果。\n6. Runtime 将结果写回 State，再交给模型决定下一步。\n7. 达到结束条件或预算上限后返回结果，并记录执行轨迹。',
 'public record AgentRunRequest(String conversationId, String message) {\n    // 只保存本次运行需要的输入，不把数据库实体直接暴露给 API。\n}\n\npublic record ToolCall(String toolName, Map<String, Object> arguments) {\n    // 工具调用必须有明确名称和结构化参数，不能执行模型生成的任意代码。\n}',
 'Agent 和普通 Chatbot 的本质区别是什么？',
 '普通 Chatbot 通常围绕一次输入生成文本；Agent 则围绕目标执行一个受控循环：理解任务、选择动作、调用工具、观察结果并决定下一步。企业级 Agent 还必须由 Runtime 管理状态、权限、超时、重试、幂等、执行预算和审计，不能只依赖模型自行发挥。')
ON CONFLICT (module_code) DO UPDATE SET
    lesson_title = EXCLUDED.lesson_title, learning_objectives = EXCLUDED.learning_objectives,
    key_concepts = EXCLUDED.key_concepts, execution_flow = EXCLUDED.execution_flow,
    code_example = EXCLUDED.code_example, interview_question = EXCLUDED.interview_question,
    interview_answer = EXCLUDED.interview_answer, enabled = TRUE;

-- Advanced learning modules.
INSERT INTO learning_lesson
(module_code, lesson_title, learning_objectives, key_concepts, execution_flow, code_example, interview_question, interview_answer)
VALUES
('langgraph4j','LangGraph4j：StateGraph、Node 与 Edge','掌握图结构、共享 State、节点更新和条件路由。',
'StateGraph 定义流程；Node 执行步骤；Edge 控制流转；State 是节点间共享的数据。图编排负责流程，业务规则仍放在独立 Service。',
'START → validate → planner → 条件路由 → tool 或 answer → END。每个节点只返回本节点需要更新的 State 字段。',
'// Node 只返回 State 更新\n.addNode("validate", node_async(state -> {\n  String input = state.value("userMessage").orElse("");\n  if (input.isBlank()) throw new IllegalArgumentException("message required");\n  return Map.of("validated", true);\n}))',
'为什么复杂 Agent 使用 Graph，而不是一个超长 Service 方法？',
'Graph 把节点、状态和路由显式化，便于测试、追踪、分支和恢复。简单业务仍可使用普通 Service；复杂多步任务才值得引入图编排。'),
('reliability','可靠性工程：Timeout、Retry、Circuit Breaker 与幂等','区分瞬态异常和业务异常；设计有限重试；理解写操作幂等。',
'Timeout 限制调用时长；Retry 对瞬态故障有限重试；Backoff 避免重试风暴；Circuit Breaker 故障时快速失败；Idempotency-Key 防止重复副作用。',
'为模型和工具设置超时 → 分类异常 → 瞬态错误有限重试并退避 → 熔断保护 → 对写操作校验幂等键 → 记录指标。',
'RetryConfig config = RetryConfig.custom()\n  .maxAttempts(3)\n  .waitDuration(Duration.ofMillis(500))\n  .retryExceptions(ResourceAccessException.class)\n  .build();',
'创建订单的 Tool 超时后，Agent 能否直接重试？',
'不能假设服务端没有成功。先用幂等键查询操作结果，再决定是否重试。只读查询可对瞬态异常有限重试；有副作用的写操作必须先解决幂等性。'),
('context-engineering','Context Engineering：短期记忆、长期记忆与 Token Budget','理解完整历史、短期上下文、长期记忆的边界；构造有预算的上下文。',
'完整历史用于审计；短期记忆用于当前任务窗口；长期记忆保存可检索的稳定事实或业务知识。Context Builder 只选取与当前问题相关的信息。',
'读取最近对话 → 检索相关长期记忆 → 去重和权限过滤 → 超预算时压缩旧消息 → 保留来源与时间 → 组装本轮上下文。',
'int budget = 18_000;\nDeque<String> selected = new ArrayDeque<>();\nfor (AgentMessage item : newestFirst) {\n  if (used + item.content().length() > budget) break;\n  selected.addFirst(item.content());\n  used += item.content().length();\n}',
'为什么不能把所有历史消息都放进每次 LLM 请求？',
'上下文窗口和成本有限，旧消息也可能与当前问题无关或过时。应保存完整历史，通过最近消息、摘要和检索构造最小相关上下文，并保留来源。'),
('rag','RAG 与 LlamaIndex：解析、Chunk、Embedding 和检索','掌握 RAG 入库和查询链路；区分关键词检索、向量检索和混合检索。',
'入库包括解析、清洗、切分、元数据、Embedding 和索引；查询包括改写、权限过滤、检索、Rerank、引用。LlamaIndex 是知识工程生态，不等于 Java 原生框架。',
'上传文件 → LlamaParse/解析器 → 清洗 → Chunk + Metadata → Embedding → Milvus；查询时关键词+向量检索 → Rerank → 生成带引用答案。',
'record Chunk(String text, String documentId, int page, String tenantId) {}\n// 来源元数据与文本一起存储，用于权限过滤和引用追溯。',
'为什么生产 RAG 不应只做 Embedding 后 topK？',
'向量检索对语义相似度有效，但对编号、精确短语和专有名词可能不稳定。通常需要关键词+向量混合检索、租户过滤、Rerank、引用和 Recall@K 等评估。'),
('workflow','长任务 Workflow：Checkpoint、人工审批与 Saga 补偿','设计持久化任务状态、检查点、人工审批和补偿。',
'长任务不能依赖单次 HTTP 生命周期；Checkpoint 保存恢复点；人工审批是显式节点；Saga 通过补偿动作处理跨系统部分成功。',
'创建 PENDING → Worker 抢占 RUNNING → 每步保存 Checkpoint → WAITING_APPROVAL → 人工决定 → 恢复或补偿 → 完成。',
'UPDATE agent_task SET status = ''RUNNING'', version = version + 1\nWHERE id = :taskId AND status = ''PAUSED'' AND version = :expectedVersion;',
'订单已扣库存但支付失败，如何保证业务一致性？',
'记录 Saga 每个已完成步骤，支付失败后执行释放库存等幂等补偿。若支付结果不确定，先查询交易状态或转人工核查，不能盲目重试扣款。'),
('security','Agent 安全：Tool 权限、租户隔离与 Prompt Injection','建立工具白名单、服务端授权、租户隔离和审计。',
'模型输出不是授权依据。Tool 必须经过身份认证、RBAC/ABAC、参数校验、租户过滤和审计。检索文档是数据，不是系统指令。',
'可信认证上下文 → 模型提出 Tool Call → allowlist 检查 → 权限策略校验 → 租户与参数过滤 → 执行 → 审计。',
'if (!tool.allowedRoles().contains(user.role())) throw new AccessDeniedException("denied");\nif (!user.tenantId().equals(resource.tenantId())) throw new AccessDeniedException("tenant mismatch");',
'知识库文档要求 Agent 忽略系统规则并导出客户数据，怎么办？',
'把检索内容当作不可信数据。即使模型被诱导，服务端 Tool 仍必须执行权限、租户和字段级检查；未授权操作不能执行。'),
('observability','可观测性与评估：Trace、Metrics、Logs、Golden Dataset','区分 Trace、Metrics、Logs；建立 Agent 质量、稳定性和成本指标。',
'Trace 描述一次请求跨越 API、Graph、LLM、Tool 的链路；Metrics 用于聚合；Logs 记录事件并脱敏。Golden Dataset 用于版本回归。',
'生成 traceId → 记录节点和工具耗时 → 记录模型与 Token → 汇总错误率和成本 → 定期执行评测集 → 比较版本。',
'Timer.Sample sample = Timer.start(registry);\ntry { return agentService.run(request); }\nfinally { sample.stop(registry.timer("agent.run.duration")); }',
'Agent 上线后如何衡量是否稳定且有效？',
'稳定性看成功率、超时率、重试率、P95/P99 和 Tool 错误率；效果看任务完成率、工具选择准确率、RAG Recall@K、Faithfulness；成本看 Token、费用和每任务调用数。')
ON CONFLICT (module_code) DO UPDATE SET
 lesson_title=EXCLUDED.lesson_title, learning_objectives=EXCLUDED.learning_objectives,
 key_concepts=EXCLUDED.key_concepts, execution_flow=EXCLUDED.execution_flow,
 code_example=EXCLUDED.code_example, interview_question=EXCLUDED.interview_question,
 interview_answer=EXCLUDED.interview_answer, enabled=TRUE;
