package com.example.agentlearning.model;

import java.time.OffsetDateTime;

/** Idempotent business effect that can be reversed by a Saga compensation. */
public record AgentTaskEffect(Long id, String taskId, String idempotencyKey,
                              String effectType, String effectPayload,
                              String status, OffsetDateTime createdAt) {
}
