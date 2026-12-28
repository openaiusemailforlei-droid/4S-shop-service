package com.example.agentlearning.model;

import java.time.OffsetDateTime;

/** Durable checkpoint for one step in a long-running Agent task. */
public record AgentTaskCheckpoint(Long id, String taskId, String stepCode,
                                  Integer stepOrder, String status,
                                  String output, OffsetDateTime updatedAt) {
}
