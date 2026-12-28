package com.example.agentlearning.controller;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;

/** Read-only tool catalog for learning and reviewing the capabilities exposed to the model. */
@RestController
@RequestMapping("/api/runtime/tools")
public class AgentToolController {

    private final boolean mcpEnabled;
    private final String mcpServerUrl;

    public AgentToolController(
            @Value("${spring.ai.mcp.client.enabled:false}") boolean mcpEnabled,
            @Value("${MCP_SERVER_URL:http://localhost:8090}") String mcpServerUrl) {
        this.mcpEnabled = mcpEnabled;
        this.mcpServerUrl = mcpServerUrl;
    }

    @GetMapping
    public ToolCatalogResponse listTools() {
        List<ToolDescriptor> localTools = List.of(
                new ToolDescriptor("explainEngineeringTopic",
                        "解释 Agent Runtime、RAG、MCP、可靠性和上下文工程等主题。",
                        "READ_ONLY", "LOCAL"),
                new ToolDescriptor("searchEngineeringKnowledge",
                        "在当前工程知识库中检索相关文本片段。",
                        "READ_ONLY", "LOCAL")
        );
        return new ToolCatalogResponse(localTools, mcpEnabled, mcpServerUrl,
                "MCP 已启用仅表示客户端配置开启；是否连接成功应以实际调用结果和运行日志为准。");
    }

    public record ToolDescriptor(String name, String description, String permissionLevel, String source) { }

    public record ToolCatalogResponse(List<ToolDescriptor> localTools, boolean mcpEnabled,
                                      String mcpServerUrl, String note) { }
}
