package com.example.agentlearning.dto;

import jakarta.validation.constraints.NotBlank;

/** Request body for the LangGraph4j graph demonstration. */
public record AgentRunRequest(
        @NotBlank(message = "请输入要提交给 Agent Runtime 的内容")
        String message
) {
}
