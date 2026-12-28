package com.example.agentlearning.model;

/** One retrieved passage with source metadata and the retrieval channel that found it. */
public record KnowledgeSearchHit(String id, String documentId, Integer chunkIndex,
                                 String content, Double score, String source) {
}
