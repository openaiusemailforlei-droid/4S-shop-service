package com.example.agentlearning.model;

/**
 * One retrieved knowledge passage with source metadata.
 * The same model is used to normalize keyword and vector retrieval results.
 */
public record KnowledgeSearchHit(
        String id,
        String documentId,
        Integer chunkIndex,
        String content,
        Double score,
        String source) {
}
