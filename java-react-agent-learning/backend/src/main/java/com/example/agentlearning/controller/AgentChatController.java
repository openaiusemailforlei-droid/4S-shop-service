package com.example.agentlearning.controller;

import com.example.agentlearning.dto.AgentChatRequest;
import com.example.agentlearning.model.AgentMessage;
import com.example.agentlearning.service.AgentChatService;
import jakarta.validation.Valid;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/** Chat API and durable conversation history endpoints. */
@RestController
@RequestMapping("/api/agent")
public class AgentChatController {

    private final AgentChatService agentChatService;

    public AgentChatController(AgentChatService agentChatService) {
        this.agentChatService = agentChatService;
    }

    @PostMapping("/chat")
    public AgentChatService.ChatTurnResult chat(@Valid @RequestBody AgentChatRequest request) {
        return agentChatService.chat(request);
    }

    @GetMapping("/conversations/{conversationId}/messages")
    public List<AgentMessage> history(@PathVariable String conversationId) {
        return agentChatService.history(conversationId);
    }
}
