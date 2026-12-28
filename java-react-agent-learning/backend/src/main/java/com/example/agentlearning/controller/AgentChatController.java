package com.example.agentlearning.controller;

import com.example.agentlearning.dto.AgentChatRequest;
import com.example.agentlearning.model.AgentMessage;
import com.example.agentlearning.service.AgentChatService;
import com.example.agentlearning.service.AgentChatStreamService;
import org.springframework.http.MediaType;
import org.springframework.web.servlet.mvc.method.annotation.SseEmitter;
import jakarta.validation.Valid;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/** Chat API and durable conversation history endpoints. */
@RestController
@RequestMapping("/api/agent")
public class AgentChatController {

    private final AgentChatService agentChatService;
    private final AgentChatStreamService streamService;

    public AgentChatController(AgentChatService agentChatService, AgentChatStreamService streamService) {
        this.agentChatService = agentChatService;
        this.streamService = streamService;
    }

    @PostMapping("/chat")
    public AgentChatService.ChatTurnResult chat(@Valid @RequestBody AgentChatRequest request) {
        return agentChatService.chat(request);
    }

    @PostMapping(value = "/chat/stream", produces = MediaType.TEXT_EVENT_STREAM_VALUE)
    public SseEmitter stream(@Valid @RequestBody AgentChatRequest request) {
        SseEmitter emitter = new SseEmitter(120_000L);
        streamService.stream(request, emitter);
        return emitter;
    }

    @GetMapping("/conversations/{conversationId}/messages")
    public List<AgentMessage> history(@PathVariable String conversationId) {
        return agentChatService.history(conversationId);
    }
}
