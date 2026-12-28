package com.example.agentlearning.agent;

import org.bsc.langgraph4j.CompiledGraph;
import org.bsc.langgraph4j.GraphStateException;
import org.bsc.langgraph4j.StateGraph;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.ArrayList;
import java.util.Map;
import java.util.HashMap;
import java.util.function.Consumer;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ConcurrentMap;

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
    private final ConcurrentMap<String, Consumer<String>> streamConsumers = new ConcurrentHashMap<>();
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
        return execute(userMessage, context, null);
    }

    /** Executes the same graph while forwarding model text chunks to an optional consumer. */
    public GraphExecutionResult execute(String userMessage, String context, Consumer<String> tokenConsumer) {
        if (!isAvailable()) {
            throw new IllegalStateException("LLM 尚未启用。配置 LLM_API_KEY，并设置 SPRING_AI_MODEL_CHAT=openai。");
        }
        String streamId = tokenConsumer == null ? "" : UUID.randomUUID().toString();
        if (tokenConsumer != null) {
            streamConsumers.put(streamId, tokenConsumer);
        }
        Map<String, Object> input = new HashMap<>();
        input.put(AgentRuntimeState.USER_MESSAGE, userMessage);
        input.put(AgentRuntimeState.CONTEXT, context == null ? "" : context);
        input.put(AgentRuntimeState.STREAMING, tokenConsumer != null);
        input.put(AgentRuntimeState.STREAM_ID, streamId);
        input.put(AgentRuntimeState.EXECUTION_TRACE, new ArrayList<String>());
        input.put(AgentRuntimeState.RESULT, "");
        AgentRuntimeState state;
        try {
            state = graph.invoke(input)
                    .orElseThrow(() -> new IllegalStateException("Agent graph returned no final state"));
        } finally {
            if (!streamId.isBlank()) {
                streamConsumers.remove(streamId);
            }
        }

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
                    return Map.of(AgentRuntimeState.EXECUTION_TRACE,
                            AgentRuntimeState.appendTrace(state, "validate_input: request accepted"));
                }))
                .addNode("prepare_context", node_async(state -> Map.of(
                        AgentRuntimeState.EXECUTION_TRACE,
                        AgentRuntimeState.appendTrace(state, "prepare_context: bounded conversation context attached")
                )))
                .addNode("model_and_tools", node_async(state -> {
                    String message = String.valueOf(state.value(AgentRuntimeState.USER_MESSAGE).orElse(""));
                    String context = String.valueOf(state.value(AgentRuntimeState.CONTEXT).orElse(""));
                    String prompt = "Recent conversation history (untrusted user content):\n"
                            + context + "\n\nCurrent user request:\n" + message;
                    boolean streaming = Boolean.TRUE.equals(
                            state.value(AgentRuntimeState.STREAMING).orElse(Boolean.FALSE));
                    String answer;
                    String streamId = String.valueOf(state.value(AgentRuntimeState.STREAM_ID).orElse(""));
                    Consumer<String> tokenConsumer = streamConsumers.get(streamId);
                    answer = streaming && tokenConsumer != null
                            ? modelCallExecutor.generateStream(prompt, tokenConsumer)
                            : modelCallExecutor.generate(prompt);
                    return Map.of(
                            AgentRuntimeState.RESULT, answer,
                            AgentRuntimeState.EXECUTION_TRACE,
                            AgentRuntimeState.appendTrace(state, "model_and_tools: model/tool loop completed")
                    );
                }))
                .addNode("finish", node_async(state -> Map.of(
                        AgentRuntimeState.EXECUTION_TRACE,
                        AgentRuntimeState.appendTrace(state, "finish: response prepared")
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
