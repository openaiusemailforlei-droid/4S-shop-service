package com.example.agentlearning.service;

import com.example.agentlearning.knowledge.KnowledgeChunker;
import com.example.agentlearning.knowledge.LlamaParseClient;
import com.example.agentlearning.knowledge.MilvusKnowledgeVectorStore;
import com.example.agentlearning.mapper.KnowledgeMapper;
import com.example.agentlearning.model.KnowledgeChunk;
import com.example.agentlearning.model.KnowledgeDocument;
import com.example.agentlearning.model.KnowledgeSearchHit;
import io.micrometer.observation.Observation;
import io.micrometer.observation.ObservationRegistry;
import org.springframework.beans.factory.ObjectProvider;
import org.springframework.stereotype.Service;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Orchestrates document parsing, chunking, relational persistence and optional vector indexing.
 * Network calls never run inside the short PostgreSQL transactions owned by the persistence service.
 */
@Service
public class KnowledgeService {

    private static final long MAX_FILE_SIZE = 10 * 1024 * 1024;

    private final KnowledgeMapper mapper;
    private final KnowledgeChunker chunker;
    private final LlamaParseClient llamaParseClient;
    private final KnowledgePersistenceService persistenceService;
    private final ObjectProvider<MilvusKnowledgeVectorStore> vectorStoreProvider;
    private final ObservationRegistry observationRegistry;

    public KnowledgeService(KnowledgeMapper mapper, KnowledgeChunker chunker,
                            LlamaParseClient llamaParseClient,
                            KnowledgePersistenceService persistenceService,
                            ObjectProvider<MilvusKnowledgeVectorStore> vectorStoreProvider,
                            ObservationRegistry observationRegistry) {
        this.mapper = mapper;
        this.chunker = chunker;
        this.llamaParseClient = llamaParseClient;
        this.persistenceService = persistenceService;
        this.vectorStoreProvider = vectorStoreProvider;
        this.observationRegistry = observationRegistry;
    }

    public KnowledgeDocument upload(String knowledgeBaseId, MultipartFile file) throws IOException {
        if (knowledgeBaseId == null || !knowledgeBaseId.matches("[a-zA-Z0-9_-]{1,100}")) {
            throw new IllegalArgumentException("知识库 ID 仅允许字母、数字、下划线和连字符");
        }
        if (file == null || file.isEmpty()) {
            throw new IllegalArgumentException("请选择非空文件");
        }
        if (file.getSize() > MAX_FILE_SIZE) {
            throw new IllegalArgumentException("单文件不能超过 10 MB");
        }

        String fileName = file.getOriginalFilename() == null ? "upload.txt" : file.getOriginalFilename();
        String lowerName = fileName.toLowerCase();
        String content;
        if (lowerName.endsWith(".txt") || lowerName.endsWith(".md") || lowerName.endsWith(".markdown")) {
            content = new String(file.getBytes(), StandardCharsets.UTF_8);
        } else if (lowerName.endsWith(".pdf") || lowerName.endsWith(".docx") || lowerName.endsWith(".pptx")) {
            content = llamaParseClient.parse(file);
        } else {
            throw new IllegalArgumentException("当前支持 TXT、Markdown、PDF、DOCX 和 PPTX 文件");
        }

        content = content.trim();
        if (content.isBlank()) {
            throw new IllegalArgumentException("解析后的文档内容为空");
        }

        List<String> chunks = chunker.split(content);
        String contentType = file.getContentType() == null ? "application/octet-stream" : file.getContentType();
        KnowledgeDocument document = persistenceService.saveProcessing(
                knowledgeBaseId, fileName, contentType, chunks);

        MilvusKnowledgeVectorStore vectorStore = vectorStoreProvider.getIfAvailable();
        try {
            if (vectorStore != null) {
                vectorStore.index(knowledgeBaseId, document.id(), chunks);
            }
            return persistenceService.markReady(knowledgeBaseId, document.id(), chunks.size());
        } catch (RuntimeException exception) {
            // Best-effort cleanup handles a partially completed remote vector write.
            if (vectorStore != null) {
                try {
                    vectorStore.deleteDocument(knowledgeBaseId, document.id());
                } catch (RuntimeException cleanupException) {
                    exception.addSuppressed(cleanupException);
                }
            }
            persistenceService.markFailed(document.id(), chunks.size(), exception.getMessage());
            throw exception;
        }
    }

    public List<KnowledgeDocument> list(String knowledgeBaseId) {
        validateKnowledgeBaseId(knowledgeBaseId);
        return mapper.findDocuments(knowledgeBaseId);
    }

    /**
     * Fuses keyword and vector rankings with Reciprocal Rank Fusion (RRF).
     * When Milvus is disabled, the same method safely degrades to keyword-only retrieval.
     */
    public List<String> searchRelevant(String knowledgeBaseId, String query) {
        return Observation.createNotStarted("agent.rag.retrieve", observationRegistry)
                .lowCardinalityKeyValue("retrieval", "hybrid-capable")
                .observe(() -> searchRelevantInternal(knowledgeBaseId, query));
    }

    private List<String> searchRelevantInternal(String knowledgeBaseId, String query) {
        validateKnowledgeBaseId(knowledgeBaseId);
        if (query == null || query.isBlank()) {
            throw new IllegalArgumentException("请输入检索关键词");
        }

        List<KnowledgeSearchHit> vectorHits = List.of();
        MilvusKnowledgeVectorStore vectorStore = vectorStoreProvider.getIfAvailable();
        if (vectorStore != null) {
            vectorHits = vectorStore.searchHits(knowledgeBaseId, query.trim(), 10);
        }
        String retrievalMode = vectorHits.isEmpty() ? "KEYWORD" : "HYBRID";
        List<KnowledgeChunk> keywordHits = mapper.searchChunks(knowledgeBaseId, query.trim(), 10);
        String retrievalMode = vectorHits.isEmpty() || keywordHits.isEmpty() ? "SINGLE_CHANNEL" : "HYBRID_RRF";

        Map<String, KnowledgeSearchHit> uniqueHits = new LinkedHashMap<>();
        Map<String, Double> fusedScores = new LinkedHashMap<>();
        addRankedHits(vectorHits, uniqueHits, fusedScores);
        List<KnowledgeSearchHit> keywordAsHits = keywordHits.stream()
                .map(chunk -> new KnowledgeSearchHit(
                        String.valueOf(chunk.id()), chunk.documentId(), chunk.chunkIndex(),
                        chunk.content(), null, "KEYWORD"))
                .toList();
        addRankedHits(keywordAsHits, uniqueHits, fusedScores);

        return fusedScores.entrySet().stream()
                .sorted(Map.Entry.<String, Double>comparingByValue().reversed())
                .limit(5)
                .map(entry -> {
                    KnowledgeSearchHit hit = uniqueHits.get(entry.getKey());
                    return "[document=" + hit.documentId() + ", chunk=" + hit.chunkIndex()
                            + ", retrieval=" + retrievalMode + ", rrf=" + String.format(java.util.Locale.ROOT, "%.5f", entry.getValue())
                            + "] " + hit.content();
                })
                .toList();
    }

    private void addRankedHits(List<KnowledgeSearchHit> hits,
                               Map<String, KnowledgeSearchHit> uniqueHits,
                               Map<String, Double> fusedScores) {
        for (int index = 0; index < hits.size(); index++) {
            KnowledgeSearchHit hit = hits.get(index);
            String key = hit.documentId() + ":" + hit.chunkIndex();
            uniqueHits.putIfAbsent(key, hit);
            double reciprocalRank = 1.0 / (60 + index + 1);
            fusedScores.merge(key, reciprocalRank, Double::sum);
        }
    }

    public List<KnowledgeChunk> search(String knowledgeBaseId, String query) {
        validateKnowledgeBaseId(knowledgeBaseId);
        if (query == null || query.isBlank()) {
            throw new IllegalArgumentException("请输入检索关键词");
        }
        return mapper.searchChunks(knowledgeBaseId, query.trim(), 10);
    }

    private void validateKnowledgeBaseId(String knowledgeBaseId) {
        if (knowledgeBaseId == null || !knowledgeBaseId.matches("[a-zA-Z0-9_-]{1,100}")) {
            throw new IllegalArgumentException("知识库 ID 仅允许字母、数字、下划线和连字符");
        }
    }

    public void delete(String knowledgeBaseId, String documentId) {
        validateKnowledgeBaseId(knowledgeBaseId);
        if (documentId == null || !documentId.matches("[a-fA-F0-9-]{36}")) {
            throw new IllegalArgumentException("文档 ID 格式不合法");
        }
        // External vector cleanup is not part of the PostgreSQL transaction.
        MilvusKnowledgeVectorStore vectorStore = vectorStoreProvider.getIfAvailable();
        if (vectorStore != null) {
            vectorStore.deleteDocument(knowledgeBaseId, documentId);
        }
        persistenceService.delete(knowledgeBaseId, documentId);
    }
}
