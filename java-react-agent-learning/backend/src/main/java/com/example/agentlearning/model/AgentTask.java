package com.example.agentlearning.model;

import java.time.OffsetDateTime;

/** Durable long-running task and its current workflow state. */
public record AgentTask(String id, String title, String description, String status,
                        String currentStep, String failureReason, Long version,
                        OffsetDateTime createdAt, OffsetDateTime updatedAt) {
}
