package com.example.agentlearning.controller;

import com.example.agentlearning.agent.ModelCallExecutor;
import com.example.agentlearning.knowledge.LlamaParseClient;
import org.springframework.beans.factory.ObjectProvider;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.LinkedHashMap;
import java.util.Map;

/** Exposes operational signals that are safe for the learning dashboard. */
@RestController
@RequestMapping("/api/runtime")
public class AgentRuntimeController {

    private final ModelCallExecutor modelExecutor;
    private final LlamaParseClient llamaParseClient;
    private final ObjectProvider<Object> vectorStoreProvider;
    private final boolean mcpEnabled;
    private final boolean vectorEnabled;

    public AgentRuntimeController(ModelCallExecutor modelExecutor,
                                  LlamaParseClient llamaParseClient,
                                  ObjectProvider<Object> vectorStoreProvider,
                                  @Value("${spring.ai.mcp.client.enabled:false}") boolean mcpEnabled,
                                  @Value("${agent.rag.vector-enabled:false}") boolean vectorEnabled) {
        this.modelExecutor = modelExecutor;
        this.llamaParseClient = llamaParseClient;
        this.vectorStoreProvider = vectorStoreProvider;
        this.mcpEnabled = mcpEnabled;
        this.vectorEnabled = vectorEnabled;
    }

    @GetMapping("/overview")
    public Map<String, Object> overview() {
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("modelAvailable", modelExecutor.isAvailable());
        result.put("circuitState", modelExecutor.circuitState());
        result.put("activeModelCalls", modelExecutor.activeCount());
        result.put("queuedModelCalls", modelExecutor.queueSize());
        result.put("modelWorkerCapacity", modelExecutor.workerCapacity());
        result.put("mcpEnabled", mcpEnabled);
        result.put("vectorEnabled", vectorEnabled);
        result.put("llamaParseConfigured", llamaParseClient.isConfigured());
        result.put("status", "UP");
        return result;
    }
}
