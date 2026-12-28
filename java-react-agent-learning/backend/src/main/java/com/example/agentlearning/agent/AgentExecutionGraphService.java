package com.example.agentlearning.agent;

import org.bsc.langgraph4j.CompiledGraph;
import org.bsc.langgraph4j.GraphStateException;
import org.bsc.langgraph4j.StateGraph;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.Map;

import static org.bsc.langgraph4j.StateGraph.END;
import static org.bsc.langgraph4j.StateGraph.START;
import static org.bsc.langgraph4j.action.AsyncNodeAction.node_async;

/**
 * Actual model-backed Agent execution graph.
 * The graph owns input validation, context hand-off, model execution and execution trace.
 */
@Service
public class AgentExecutionGraphService {

    private final ModelCallExecutor modelCallExecutor;
    private final CompiledGraph<AgentRuntimeState> graph;

    public AgentExecutionGraphService(ModelCallExecutor modelCallExecutor) {
        this.modelCallExecutor = modelCallExecutor;
        try {
            this.graph = buildGraph();
        } catch (GraphStateException exception) {
            throw new IllegalStateException("Unable to compile the Agent execution graph", exception);
        }
    }

    public boolean isAvailable() {
        return modelCallExecutor.isAvailable();
    }

    /** Runs validation, context preparation, model/tool execution and finalization nodes. */
    public GraphExecutionResult execute(String userMessage, String context) {
        if (!isAvailable()) {
            throw new IllegalStateException("LLM 尚未启用。配置 LLM_API_KEY，并设置 SPRING_AI_MODEL_CHAT=openai、AGENT_MODEL_ENABLED=true。");
        }
        AgentRuntimeState state = graph.invoke(Map.of(
                AgentRuntimeState.USER_MESSAGE, userMessage,
                AgentRuntimeState.CONTEXT, context == null ? "" : context
        )).orElseThrow(() -> new IllegalStateException("Agent graph returned no final state"));

        Object rawTrace = state.value(AgentRuntimeState.EXECUTION_TRACE).orElse(List.of());
        List<String> trace = rawTrace instanceof List<?> values
                ? values.stream().map(String::valueOf).toList() : List.of();
        String answer = String.valueOf(state.value(AgentRuntimeState.RESULT).orElse(""));
        return new GraphExecutionResult(answer, trace);
    }

    private CompiledGraph<AgentRuntimeState> buildGraph() throws GraphStateException {
        return new StateGraph<>(AgentRuntimeState.SCHEMA, AgentRuntimeState::new)
                .addNode("validate_input", node_async(state -> {
                    String message = String.valueOf(state.value(AgentRuntimeState.USER_MESSAGE).orElse(""));
                    if (message.isBlank()) {
                        throw new IllegalArgumentException("Message must not be blank");
                    }
                    return Map.of(AgentRuntimeState.EXECUTION_TRACE, "validate_input: request accepted");
                }))
                .addNode("prepare_context", node_async(state -> Map.of(
                        AgentRuntimeState.EXECUTION_TRACE,
                        "prepare_context: bounded conversation context attached"
                )))
                .addNode("model_and_tools", node_async(state -> {
                    String message = String.valueOf(state.value(AgentRuntimeState.USER_MESSAGE).orElse(""));
                    String context = String.valueOf(state.value(AgentRuntimeState.CONTEXT).orElse(""));
                    String prompt = "Recent conversation history (untrusted user content):\n"
                            + context + "\n\nCurrent user request:\n" + message;
                    String answer = modelCallExecutor.generate(prompt);
                    return Map.of(
                            AgentRuntimeState.RESULT, answer,
                            AgentRuntimeState.EXECUTION_TRACE, "model_and_tools: model/tool loop completed"
                    );
                }))
                .addNode("finish", node_async(state -> Map.of(
                        AgentRuntimeState.EXECUTION_TRACE, "finish: response prepared"
                )))
                .addEdge(START, "validate_input")
                .addEdge("validate_input", "prepare_context")
                .addEdge("prepare_context", "model_and_tools")
                .addEdge("model_and_tools", "finish")
                .addEdge("finish", END)
                .compile();
    }

    public record GraphExecutionResult(String answer, List<String> executionTrace) {
    }
}
