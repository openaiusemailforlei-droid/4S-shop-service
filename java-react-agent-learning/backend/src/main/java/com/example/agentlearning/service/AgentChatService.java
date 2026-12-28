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

/** Coordinates PostgreSQL history, Redis short-term context and LangGraph4j execution. */
@Service
public class AgentChatService {

    private static final int MAX_CONTEXT_CHARACTERS = 18_000;
    private static final int MAX_CONTEXT_MESSAGES = 24;

    private final AgentExecutionGraphService executionGraph;
    private final AgentMessageMapper messageMapper;
    private final ConversationContextCache contextCache;
    private final Semaphore requestLimit;

    public AgentChatService(AgentExecutionGraphService executionGraph,
                            AgentMessageMapper messageMapper,
                            ConversationContextCache contextCache,
                            @Value("${agent.runtime.max-concurrent-requests:4}") int maxConcurrentRequests) {
        this.executionGraph = executionGraph;
        this.messageMapper = messageMapper;
        this.contextCache = contextCache;
        this.requestLimit = new Semaphore(Math.max(1, maxConcurrentRequests));
    }

    /** Persists the user turn before the model call so failures never erase the original input. */
    public ChatTurnResult chat(AgentChatRequest request) {
        if (!executionGraph.isAvailable()) {
            throw new IllegalStateException("LLM 尚未启用。配置 LLM_API_KEY，并设置 SPRING_AI_MODEL_CHAT=openai、AGENT_MODEL_ENABLED=true。");
        }
        if (!requestLimit.tryAcquire()) {
            throw new IllegalStateException("当前 Agent 请求较多，请稍后重试。");
        }
        try {
            String conversationId = resolveConversation(request);
            String cachedContext = contextCache.get(conversationId);
            messageMapper.insertMessage(conversationId, "user", request.message());
            String context = cachedContext == null
                    ? buildBoundedContext(messageMapper.findMessages(conversationId))
                    : appendBounded(cachedContext, "user: " + request.message());

            AgentExecutionGraphService.GraphExecutionResult graphResult;
            try {
                graphResult = executionGraph.execute(request.message(), context);
            } catch (RuntimeException exception) {
                contextCache.put(conversationId, context);
                throw exception;
            }

            messageMapper.insertMessage(conversationId, "assistant", graphResult.answer());
            messageMapper.touchConversation(conversationId);
            contextCache.put(conversationId, appendBounded(context, "assistant: " + graphResult.answer()));
            return new ChatTurnResult(conversationId, graphResult.answer(), graphResult.executionTrace());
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
        String id = request.conversationId();
        if (id == null || id.isBlank()) {
            id = UUID.randomUUID().toString();
            String title = request.message().length() > 60 ? request.message().substring(0, 60) : request.message();
            messageMapper.createConversation(id, title, "default");
        } else if (!messageMapper.conversationExists(id)) {
            throw new IllegalArgumentException("会话不存在或不可访问");
        }
        return id;
    }

    /** Rebuilds a bounded window from PostgreSQL when Redis has no cache entry. */
    private String buildBoundedContext(List<AgentMessage> history) {
        Deque<String> selected = new ArrayDeque<>();
        int remaining = MAX_CONTEXT_CHARACTERS;
        int count = 0;
        for (int index = history.size() - 1; index >= 0 && count < MAX_CONTEXT_MESSAGES; index--) {
            AgentMessage item = history.get(index);
            String line = item.role() + ": " + item.content();
            if (line.length() > remaining) {
                if (selected.isEmpty() && remaining > 0) selected.addFirst(line.substring(line.length() - remaining));
                break;
            }
            selected.addFirst(line);
            remaining -= line.length() + 1;
            count++;
        }
        return String.join("\n", selected);
    }

    private String appendBounded(String current, String next) {
        String combined = current == null || current.isBlank() ? next : current + "\n" + next;
        return combined.length() <= MAX_CONTEXT_CHARACTERS
                ? combined : combined.substring(combined.length() - MAX_CONTEXT_CHARACTERS);
    }

    public record ChatTurnResult(String conversationId, String answer, List<String> executionTrace) { }
}
