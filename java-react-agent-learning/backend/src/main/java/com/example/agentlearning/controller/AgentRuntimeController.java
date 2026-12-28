package com.example.agentlearning.controller;

import com.example.agentlearning.agent.ModelCallExecutor;
import com.example.agentlearning.knowledge.LlamaParseClient;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Exposes operational signals and a read-only view of the model's available tool catalog. */
@RestController
@RequestMapping("/api/runtime")
public class AgentRuntimeController {

    private final ModelCallExecutor modelExecutor;
    private final LlamaParseClient llamaParseClient;
    private final boolean mcpEnabled;
    private final boolean vectorEnabled;
    private final String mcpServerUrl;
    private final List<String> allowedMcpTools;

    public AgentRuntimeController(ModelCallExecutor modelExecutor,
                                  LlamaParseClient llamaParseClient,
                                  @Value("${spring.ai.mcp.client.enabled:false}") boolean mcpEnabled,
                                  @Value("${agent.rag.vector-enabled:false}") boolean vectorEnabled,
                                  @Value("${MCP_SERVER_URL:http://localhost:8090}") String mcpServerUrl,
                                  @Value("${agent.tools.mcp-allowlist:}") String allowlist) {
        this.modelExecutor = modelExecutor;
        this.llamaParseClient = llamaParseClient;
        this.mcpEnabled = mcpEnabled;
        this.vectorEnabled = vectorEnabled;
        this.mcpServerUrl = mcpServerUrl;
        this.allowedMcpTools = Arrays.stream(allowlist.split(","))
                .map(String::trim)
                .filter(value -> !value.isBlank())
                .toList();
    }

    @GetMapping("/overview")
    public Map<String, Object> overview() {
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("modelAvailable", modelExecutor.isAvailable());
        result.put("circuitState", modelExecutor.circuitState());
        result.put("activeModelCalls", modelExecutor.activeCount());
        result.put("queuedModelCalls", modelExecutor.queueSize());
        result.put("modelWorkerCapacity", modelExecutor.workerCapacity());
        ModelCallExecutor.UsageSummary usage = modelExecutor.usageSummary();
        result.put("inputTokens", usage.inputTokens());
        result.put("outputTokens", usage.outputTokens());
        result.put("estimatedCostUsd", usage.estimatedCostUsd());
        result.put("costRatesConfigured", usage.costRatesConfigured());
        result.put("mcpEnabled", mcpEnabled);
        result.put("vectorEnabled", vectorEnabled);
        result.put("llamaParseConfigured", llamaParseClient.isConfigured());
        result.put("status", "UP");
        return result;
    }

    @GetMapping("/tools")
    public ToolCatalog tools() {
        List<ToolDescriptor> localTools = List.of(
                new ToolDescriptor("explainEngineeringTopic",
                        "Explain enterprise Agent Runtime, RAG, MCP, reliability and memory concepts.",
                        "READ_ONLY", "LOCAL"),
                new ToolDescriptor("searchEngineeringKnowledge",
                        "Search the engineering knowledge base and return matching passages.",
                        "READ_ONLY", "LOCAL")
        );
        return new ToolCatalog(localTools, mcpEnabled, mcpServerUrl, allowedMcpTools,
                "MCP tools are passed to the model only when their exact names are included in MCP_TOOL_ALLOWLIST. "
                        + "This catalog is read-only; changing tools requires configuration review and redeployment.");
    }

    public record ToolDescriptor(String name, String description, String permissionLevel, String source) { }

    public record ToolCatalog(List<ToolDescriptor> localTools, boolean mcpEnabled,
                              String mcpServerUrl, List<String> allowedMcpTools, String note) { }
}
