package com.example.agentlearning.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

/** Validated request for a conversation turn. */
public record AgentChatRequest(
        String conversationId,
        @NotBlank(message = "请输入消息内容")
        @Size(max = 12000, message = "单条消息不能超过 12000 个字符")
        String message
) {
}
