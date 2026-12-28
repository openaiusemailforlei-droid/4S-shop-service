package com.example.agentlearning.model;

import java.time.OffsetDateTime;

/** A durable user, assistant, or tool message in a conversation. */
public record AgentMessage(Long id, String conversationId, String role,
                           String content, OffsetDateTime createdAt) {
}
