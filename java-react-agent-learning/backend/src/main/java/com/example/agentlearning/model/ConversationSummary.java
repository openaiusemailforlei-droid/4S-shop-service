package com.example.agentlearning.model;

import java.time.OffsetDateTime;

/** Compact long-term summary and the last message included in that summary. */
public record ConversationSummary(String conversationId, String summaryText,
                                  Long summarizedThroughMessageId, Long version,
                                  OffsetDateTime updatedAt) {
}
