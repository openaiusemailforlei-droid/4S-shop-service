package com.example.agentlearning.service;

import com.example.agentlearning.dto.AgentChatRequest;
import org.springframework.scheduling.annotation.Async;
import org.springframework.stereotype.Service;
import org.springframework.web.servlet.mvc.method.annotation.SseEmitter;

import java.io.IOException;
import java.util.Map;
import java.util.concurrent.CancellationException;
import java.util.concurrent.atomic.AtomicBoolean;

/**
 * Runs a durable Agent turn on a bounded worker and forwards text and execution events over SSE.
 * A disconnected browser cancels the model stream on the next emitted token.
 */
@Service
public class AgentChatStreamService {

    private final AgentChatService chatService;

    public AgentChatStreamService(AgentChatService chatService) {
        this.chatService = chatService;
    }

    @Async("agentStreamExecutor")
    public void stream(AgentChatRequest request, SseEmitter emitter) {
        AtomicBoolean cancelled = new AtomicBoolean(false);
        emitter.onCompletion(() -> cancelled.set(true));
        emitter.onTimeout(() -> cancelled.set(true));
        emitter.onError(error -> cancelled.set(true));

        try {
            send(emitter, "status", Map.of("state", "started"));
            AgentChatService.ChatTurnResult result = chatService.chat(request, token -> {
                if (cancelled.get()) {
                    throw new CancellationException("SSE client disconnected; cancel the model stream.");
                }
                send(emitter, "token", token);
            });
            if (cancelled.get()) {
                return;
            }
            for (String traceEntry : result.executionTrace()) {
                send(emitter, "trace", Map.of("step", traceEntry));
            }
            send(emitter, "done", result);
            emitter.complete();
        } catch (RuntimeException exception) {
            if (!cancelled.get()) {
                try {
                    send(emitter, "error", Map.of(
                            "message", exception.getMessage() == null ? "Agent stream failed" : exception.getMessage()
                    ));
                } catch (RuntimeException ignored) {
                    // The client may have disconnected; there is no recipient for another event.
                }
            }
            emitter.complete();
        }
    }

    private void send(SseEmitter emitter, String eventName, Object data) {
        try {
            emitter.send(SseEmitter.event().name(eventName).data(data));
        } catch (IOException exception) {
            throw new IllegalStateException("SSE client disconnected", exception);
        }
    }
}
