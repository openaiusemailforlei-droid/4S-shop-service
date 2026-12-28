package com.example.agentlearning.knowledge;

/** A text passage returned by semantic or lexical retrieval. */
public record KnowledgeVectorResult(String content, String retrievalMethod) {
}
