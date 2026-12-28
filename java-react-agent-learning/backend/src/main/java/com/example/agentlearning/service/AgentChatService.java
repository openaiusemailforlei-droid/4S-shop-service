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
import java.util.function.Consumer;
import java.util.concurrent.Semaphore;

/** Coordinates PostgreSQL history, Redis short-term context, long-term summaries and LangGraph4j. */
@Service
public class AgentChatService {

    private static final int MAX_CONTEXT_CHARACTERS = 18_000;
    private static final int MAX_CONTEXT_MESSAGES = 24;

    private final AgentExecutionGraphService executionGraph;
    private final AgentMessageMapper messageMapper;
    private final ConversationContextCache contextCache;
    private final ConversationSummaryService summaryService;
    private final Semaphore requestLimit;

    public AgentChatService(AgentExecutionGraphService executionGraph,
                            AgentMessageMapper messageMapper,
                            ConversationContextCache contextCache,
                            ConversationSummaryService summaryService,
                            @Value("${agent.runtime.max-concurrent-requests:4}") int maxConcurrentRequests) {
        this.executionGraph = executionGraph;
        this.messageMapper = messageMapper;
        this.contextCache = contextCache;
        this.summaryService = summaryService;
        this.requestLimit = new Semaphore(Math.max(1, maxConcurrentRequests));
    }

    /** Persists the user turn before the model call so failures never erase the original input. */
    public ChatTurnResult chat(AgentChatRequest request) {
        return chat(request, null);
    }

    /** Same durable chat flow with an optional token callback for SSE clients. */
    public ChatTurnResult chat(AgentChatRequest request, Consumer<String> tokenConsumer) {
        if (!executionGraph.isAvailable()) {
            throw new IllegalStateException("LLM 尚未启用。配置 LLM_API_KEY，并设置 SPRING_AI_MODEL_CHAT=openai。");
        }
        if (!requestLimit.tryAcquire()) {
            throw new IllegalStateException("当前 Agent 请求较多，请稍后重试。");
        }
        try {
            String conversationId = resolveConversation(request);
            String cachedContext = contextCache.get(conversationId);
            messageMapper.insertMessage(conversationId, "user", request.message());

            List<AgentMessage> history = messageMapper.findMessages(conversationId);
            String summary = summaryService.refreshAndGet(conversationId, history);
            String context;
            if (cachedContext != null && history.size() <= MAX_CONTEXT_MESSAGES) {
                context = appendBounded(cachedContext, "user: " + request.message());
            } else {
                String recent = buildBoundedContext(history);
                context = summary.isBlank() ? recent
                        : "Long-term conversation summary:\n" + summary + "\n\nRecent messages:\n" + recent;
            }

            // Cache the user turn before the external call so a later database/model failure is recoverable.
            contextCache.put(conversationId, context);
            AgentExecutionGraphService.GraphExecutionResult graphResult;
            try {
                graphResult = executionGraph.execute(request.message(), context, tokenConsumer);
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

    /** Keeps only the most recent messages within the configured character budget. */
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
