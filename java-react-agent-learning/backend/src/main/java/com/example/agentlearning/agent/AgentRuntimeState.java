package com.example.agentlearning.agent;

import org.bsc.langgraph4j.state.AgentState;
import org.bsc.langgraph4j.state.Channel;
import org.bsc.langgraph4j.state.Channels;

import java.util.ArrayList;
import java.util.Map;
import java.util.function.Consumer;

/**
 * Shared state passed between LangGraph4j nodes.
 * Each channel defines how a node is allowed to update a value.
 */
public class AgentRuntimeState extends AgentState {

    public static final String USER_MESSAGE = "userMessage";
    public static final String CONTEXT = "context";
    public static final String EXECUTION_TRACE = "executionTrace";
    public static final String RESULT = "result";
    public static final String STREAM_CONSUMER = "streamConsumer";
    public static final String STREAMING = "streaming";

    public static final Map<String, Channel<?>> SCHEMA = Map.of(
            USER_MESSAGE, Channels.base(() -> ""),
            CONTEXT, Channels.base(() -> ""),
            EXECUTION_TRACE, Channels.appender(ArrayList::new),
            RESULT, Channels.base(() -> ""),
            STREAM_CONSUMER, Channels.base(() -> (Consumer<String>) ignored -> { }),
            STREAMING, Channels.base(() -> false)
    );

    public AgentRuntimeState(Map<String, Object> initialData) {
        super(initialData);
    }
}
