package com.example.agentlearning.service;

import com.example.agentlearning.agent.AgentExecutionGraphService;
import com.example.agentlearning.dto.AgentChatRequest;
import com.example.agentlearning.mapper.AgentMessageMapper;
import com.example.agentlearning.model.AgentMessage;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import java.util.ArrayDeque;
import java.util.Deque;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.Semaphore;

/**
 * Coordinates durable conversation history with the LangGraph4j execution graph.
 * External model calls run outside database transactions.
 */
@Service
public class AgentChatService {

    private static final int MAX_CONTEXT_CHARACTERS = 18_000;
    private static final int MAX_CONTEXT_MESSAGES = 24;

    private final AgentExecutionGraphService executionGraph;
    private final AgentMessageMapper messageMapper;
    private final Semaphore requestLimit;

    public AgentChatService(AgentExecutionGraphService executionGraph,
                            AgentMessageMapper messageMapper,
                            @Value("${agent.runtime.max-concurrent-requests:4}") int maxConcurrentRequests) {
        this.executionGraph = executionGraph;
        this.messageMapper = messageMapper;
        this.requestLimit = new Semaphore(Math.max(1, maxConcurrentRequests));
    }

    /**
     * Persists the user input first, runs the graph, then persists the assistant answer.
     * A model failure does not erase the user's original message.
     */
    public ChatTurnResult chat(AgentChatRequest request) {
        if (!executionGraph.isAvailable()) {
            throw new IllegalStateException("LLM 尚未启用。配置 LLM_API_KEY，并设置 SPRING_AI_MODEL_CHAT=openai、AGENT_MODEL_ENABLED=true。");
        }
        if (!requestLimit.tryAcquire()) {
            throw new IllegalStateException("当前 Agent 请求较多，请稍后重试。");
        }

        try {
            String conversationId = resolveConversation(request);
            messageMapper.insertMessage(conversationId, "user", request.message());
            String context = buildBoundedContext(messageMapper.findMessages(conversationId));

            AgentExecutionGraphService.GraphExecutionResult graphResult =
                    executionGraph.execute(request.message(), context);

            String answer = graphResult.answer();
            messageMapper.insertMessage(conversationId, "assistant", answer);
            messageMapper.touchConversation(conversationId);
            return new ChatTurnResult(conversationId, answer, graphResult.executionTrace());
        } finally {
            requestLimit.release();
        }
    }

    public List<AgentMessage> history(String conversationId) {
        if (!messageMapper.conversationExists(conversationId)) {
            throw new IllegalArgumentException("会话不存在或不可访问");
        }
        return messageMapper.findMessages(conversationId);
    }

    private String resolveConversation(AgentChatRequest request) {
        String conversationId = request.conversationId();
        if (conversationId == null || conversationId.isBlank()) {
            conversationId = UUID.randomUUID().toString();
            String title = request.message().length() > 60
                    ? request.message().substring(0, 60) : request.message();
            messageMapper.createConversation(conversationId, title, "default");
        } else if (!messageMapper.conversationExists(conversationId)) {
            throw new IllegalArgumentException("会话不存在或不可访问");
        }
        return conversationId;
    }

    /** Keeps the newest messages within a fixed character budget to bound prompt growth. */
    private String buildBoundedContext(List<AgentMessage> history) {
        Deque<String> selected = new ArrayDeque<>();
        int remaining = MAX_CONTEXT_CHARACTERS;
        int count = 0;
        for (int index = history.size() - 1; index >= 0 && count < MAX_CONTEXT_MESSAGES; index--) {
            AgentMessage message = history.get(index);
            String line = message.role() + ": " + message.content();
            if (line.length() > remaining) {
                if (selected.isEmpty() && remaining > 0) {
                    selected.addFirst(line.substring(line.length() - remaining));
                }
                break;
            }
            selected.addFirst(line);
            remaining -= line.length() + 1;
            count++;
        }
        return String.join("\n", selected);
    }

    public record ChatTurnResult(String conversationId, String answer, List<String> executionTrace) {
    }
}
