package com.example.agentlearning.controller;

import com.example.agentlearning.agent.AgentGraphService;
import com.example.agentlearning.agent.AgentGraphService.GraphDemoResult;
import com.example.agentlearning.dto.AgentRunRequest;
import jakarta.validation.Valid;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/** API for observing a real LangGraph4j graph execution. */
@RestController
@RequestMapping("/api/agent")
public class AgentGraphController {

    private final AgentGraphService agentGraphService;

    public AgentGraphController(AgentGraphService agentGraphService) {
        this.agentGraphService = agentGraphService;
    }

    @PostMapping("/graph-demo")
    public GraphDemoResult executeGraph(@Valid @RequestBody AgentRunRequest request) {
        return agentGraphService.execute(request.message());
    }
}
