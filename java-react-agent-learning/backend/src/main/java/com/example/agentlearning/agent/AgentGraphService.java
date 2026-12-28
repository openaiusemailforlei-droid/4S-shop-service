package com.example.agentlearning.agent;

import org.bsc.langgraph4j.CompiledGraph;
import org.bsc.langgraph4j.GraphStateException;
import org.bsc.langgraph4j.StateGraph;
import org.springframework.stereotype.Service;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;

import static org.bsc.langgraph4j.StateGraph.END;
import static org.bsc.langgraph4j.StateGraph.START;
import static org.bsc.langgraph4j.action.AsyncNodeAction.node_async;

/** Deterministic graph for learning LangGraph4j State, Node, Edge and execution trace. */
@Service
public class AgentGraphService {

    private final CompiledGraph<AgentRuntimeState> graph;

    public AgentGraphService() {
        try {
            this.graph = buildGraph();
        } catch (GraphStateException exception) {
            throw new IllegalStateException("Unable to compile the learning graph", exception);
        }
    }

    public GraphDemoResult execute(String userMessage) {
        Map<String, Object> input = Map.of(
                AgentRuntimeState.USER_MESSAGE, userMessage,
                AgentRuntimeState.CONTEXT, "",
                AgentRuntimeState.EXECUTION_TRACE, new ArrayList<String>(),
                AgentRuntimeState.RESULT, "",
                AgentRuntimeState.STREAM_ID, "",
                AgentRuntimeState.STREAMING, false
        );
        AgentRuntimeState finalState = graph.invoke(input)
                .orElseThrow(() -> new IllegalStateException("Graph execution returned no final state"));

        Object rawTrace = finalState.value(AgentRuntimeState.EXECUTION_TRACE).orElse(List.of());
        List<String> trace = rawTrace instanceof List<?> values
                ? values.stream().map(String::valueOf).toList() : List.of();
        String result = String.valueOf(finalState.value(AgentRuntimeState.RESULT).orElse(""));
        return new GraphDemoResult(result, trace);
    }

    private CompiledGraph<AgentRuntimeState> buildGraph() throws GraphStateException {
        return new StateGraph<>(AgentRuntimeState.SCHEMA, AgentRuntimeState::new)
                .addNode("validate_input", node_async(state -> {
                    String message = String.valueOf(state.value(AgentRuntimeState.USER_MESSAGE).orElse(""));
                    if (message.isBlank()) throw new IllegalArgumentException("Message must not be blank");
                    return Map.of(AgentRuntimeState.EXECUTION_TRACE,
                            AgentRuntimeState.appendTrace(state, "validate_input: input accepted"));
                }))
                .addNode("process_request", node_async(state -> {
                    String message = String.valueOf(state.value(AgentRuntimeState.USER_MESSAGE).orElse(""));
                    return Map.of(
                            AgentRuntimeState.RESULT, "Graph received your request: " + message,
                            AgentRuntimeState.EXECUTION_TRACE,
                            AgentRuntimeState.appendTrace(state, "process_request: state updated")
                    );
                }))
                .addNode("finish", node_async(state -> Map.of(
                        AgentRuntimeState.EXECUTION_TRACE,
                        AgentRuntimeState.appendTrace(state, "finish: final state prepared")
                )))
                .addEdge(START, "validate_input")
                .addEdge("validate_input", "process_request")
                .addEdge("process_request", "finish")
                .addEdge("finish", END)
                .compile();
    }

    public record GraphDemoResult(String result, List<String> executionTrace) {
    }
}
