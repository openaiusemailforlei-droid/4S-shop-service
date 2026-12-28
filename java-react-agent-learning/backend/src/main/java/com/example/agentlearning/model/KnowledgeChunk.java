package com.example.agentlearning.model;

/** A searchable text segment that retains its source document identity. */
public record KnowledgeChunk(Long id, String documentId, String knowledgeBaseId,
                             Integer chunkIndex, String content) {
}
