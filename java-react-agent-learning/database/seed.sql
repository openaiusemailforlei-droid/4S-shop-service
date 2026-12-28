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
