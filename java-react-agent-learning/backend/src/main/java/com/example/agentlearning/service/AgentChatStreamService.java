package com.example.agentlearning.service;

import com.example.agentlearning.dto.AgentChatRequest;
import org.springframework.scheduling.annotation.Async;
import org.springframework.stereotype.Service;
import org.springframework.web.servlet.mvc.method.annotation.SseEmitter;

import java.io.IOException;
import java.util.Map;

/** Runs one durable Agent turn on a bounded worker and forwards tokens as Server-Sent Events. */
@Service
public class AgentChatStreamService {

    private final AgentChatService chatService;

    public AgentChatStreamService(AgentChatService chatService) {
        this.chatService = chatService;
    }

    @Async("agentStreamExecutor")
    public void stream(AgentChatRequest request, SseEmitter emitter) {
        try {
            send(emitter, "status", Map.of("state", "started"));
            AgentChatService.ChatTurnResult result = chatService.chat(request,
                    token -> send(emitter, "token", token));
            send(emitter, "done", result);
            emitter.complete();
        } catch (RuntimeException exception) {
            try {
                send(emitter, "error", Map.of(
                        "message", exception.getMessage() == null ? "Agent stream failed" : exception.getMessage()
                ));
            } catch (RuntimeException ignored) {
                // The client may have disconnected; there is no recipient for another event.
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
