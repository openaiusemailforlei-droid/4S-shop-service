package com.example.agentlearning.model;

import java.time.OffsetDateTime;

/** A versioned, reproducible retrieval evaluation example. */
public record RagEvaluationCase(
        Long id,
        String datasetVersion,
        String knowledgeBaseId,
        String queryText,
        String expectedTerms,
        Boolean enabled,
        OffsetDateTime createdAt) {
}
