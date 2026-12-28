package com.example.agentlearning.model;

import java.time.OffsetDateTime;

/** Immutable historical version of a durable conversation summary. */
public record ConversationSummaryHistory(
        String conversationId,
        Long version,
        String summaryText,
        Long summarizedThroughMessageId,
        OffsetDateTime createdAt) {
}
