package com.example.agentlearning.model;

import java.time.OffsetDateTime;

/** Reversible inventory reservation used to demonstrate a database side effect. */
public record InventoryReservation(Long id, String taskId, String idempotencyKey,
                                   String sku, Integer quantity, String status,
                                   OffsetDateTime createdAt, OffsetDateTime updatedAt) {
}
