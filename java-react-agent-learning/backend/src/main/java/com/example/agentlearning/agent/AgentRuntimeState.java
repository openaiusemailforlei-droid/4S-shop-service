package com.example.agentlearning.agent;

import org.bsc.langgraph4j.state.AgentState;
import org.bsc.langgraph4j.state.Channel;
import org.bsc.langgraph4j.state.Channels;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;

/**
 * Serializable shared state for LangGraph4j nodes.
 * Bare channels avoid storing non-serializable lambda suppliers in the graph schema.
 */
public class AgentRuntimeState extends AgentState {

    public static final String USER_MESSAGE = "userMessage";
    public static final String CONTEXT = "context";
    public static final String EXECUTION_TRACE = "executionTrace";
    public static final String RESULT = "result";
    public static final String STREAM_ID = "streamId";
    public static final String STREAMING = "streaming";

    public static final Map<String, Channel<?>> SCHEMA = Map.of(
            USER_MESSAGE, Channels.bare(),
            CONTEXT, Channels.bare(),
            EXECUTION_TRACE, Channels.bare(),
            RESULT, Channels.bare(),
            STREAM_ID, Channels.bare(),
            STREAMING, Channels.bare()
    );

    public AgentRuntimeState(Map<String, Object> initialData) {
        super(initialData);
    }

    /** Returns a new trace list; nodes never mutate the current shared state in place. */
    public static List<String> appendTrace(AgentRuntimeState state, String entry) {
        Object current = state.value(EXECUTION_TRACE).orElse(List.of());
        List<String> trace = new ArrayList<>();
        if (current instanceof List<?> values) {
            values.stream().map(String::valueOf).forEach(trace::add);
        }
        trace.add(entry);
        return trace;
    }
}
