package com.example.agentlearning.model;

import java.time.OffsetDateTime;

/** Metadata and processing status for an uploaded knowledge document. */
public record KnowledgeDocument(String id, String knowledgeBaseId, String fileName,
                                String contentType, String status, Integer chunkCount,
                                String errorMessage, OffsetDateTime createdAt) {
}
