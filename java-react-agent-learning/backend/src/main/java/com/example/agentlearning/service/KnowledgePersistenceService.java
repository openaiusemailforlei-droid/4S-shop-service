package com.example.agentlearning.service;

import com.example.agentlearning.mapper.KnowledgeMapper;
import com.example.agentlearning.model.KnowledgeDocument;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;
import java.util.UUID;

/**
 * Owns short PostgreSQL transactions for document metadata and chunks.
 * Remote parsing and vector indexing are deliberately kept outside database transactions.
 */
@Service
public class KnowledgePersistenceService {

    private final KnowledgeMapper mapper;

    public KnowledgePersistenceService(KnowledgeMapper mapper) {
        this.mapper = mapper;
    }

    @Transactional
    public KnowledgeDocument saveProcessing(String knowledgeBaseId, String fileName,
                                            String contentType, List<String> chunks) {
        String documentId = UUID.randomUUID().toString();
        KnowledgeDocument document = new KnowledgeDocument(documentId, knowledgeBaseId, fileName,
                contentType, "PROCESSING", 0, null, null);
        mapper.insertDocument(document);
        for (int index = 0; index < chunks.size(); index++) {
            mapper.insertChunk(documentId, knowledgeBaseId, index, chunks.get(index));
        }
        return document;
    }

    @Transactional
    public KnowledgeDocument markReady(String knowledgeBaseId, String documentId, int chunkCount) {
        mapper.updateDocumentStatus(documentId, "READY", chunkCount, null);
        return mapper.findDocuments(knowledgeBaseId).stream()
                .filter(document -> document.id().equals(documentId)).findFirst()
                .orElseThrow(() -> new IllegalStateException("Document was saved but could not be reloaded"));
    }

    @Transactional
    public void markFailed(String documentId, int chunkCount, String reason) {
        mapper.updateDocumentStatus(documentId, "FAILED", chunkCount, reason);
    }

    @Transactional
    public void delete(String knowledgeBaseId, String documentId) {
        if (mapper.deleteDocument(documentId, knowledgeBaseId) != 1) {
            throw new IllegalArgumentException("文档不存在或不属于当前知识库");
        }
    }
}
