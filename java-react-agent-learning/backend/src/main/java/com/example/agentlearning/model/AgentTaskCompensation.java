package com.example.agentlearning.model;

import java.time.OffsetDateTime;

/** Audit record for a compensating action. */
public record AgentTaskCompensation(Long id, String taskId, Long effectId,
                                    String compensationAction, String status,
                                    String errorMessage, OffsetDateTime createdAt,
                                    OffsetDateTime completedAt) {
}
