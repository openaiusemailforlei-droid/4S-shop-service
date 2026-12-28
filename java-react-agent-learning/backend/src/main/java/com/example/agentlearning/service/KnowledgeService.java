package com.example.agentlearning.service;

import com.example.agentlearning.knowledge.KnowledgeChunker;
import com.example.agentlearning.knowledge.LlamaParseClient;
import com.example.agentlearning.knowledge.MilvusKnowledgeVectorStore;
import org.springframework.beans.factory.ObjectProvider;
import com.example.agentlearning.mapper.KnowledgeMapper;
import com.example.agentlearning.model.KnowledgeChunk;
import com.example.agentlearning.model.KnowledgeDocument;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.UUID;

/**
 * Document ingestion pipeline: parse -> normalize -> chunk -> persist.
 * TXT/Markdown are parsed locally; PDF/Office formats are delegated to LlamaParse.
 */
@Service
public class KnowledgeService {

    private static final long MAX_FILE_SIZE = 10 * 1024 * 1024;

    private final KnowledgeMapper mapper;
    private final KnowledgeChunker chunker;
    private final LlamaParseClient llamaParseClient;
    private final ObjectProvider<MilvusKnowledgeVectorStore> vectorStoreProvider;

    public KnowledgeService(KnowledgeMapper mapper, KnowledgeChunker chunker,
                            LlamaParseClient llamaParseClient,
                            ObjectProvider<MilvusKnowledgeVectorStore> vectorStoreProvider) {
        this.mapper = mapper;
        this.chunker = chunker;
        this.llamaParseClient = llamaParseClient;
        this.vectorStoreProvider = vectorStoreProvider;
    }

    @Transactional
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

        String documentId = UUID.randomUUID().toString();
        KnowledgeDocument document = new KnowledgeDocument(documentId, knowledgeBaseId, fileName,
                file.getContentType() == null ? "application/octet-stream" : file.getContentType(),
                "PROCESSING", 0, null, null);
        mapper.insertDocument(document);

        List<String> chunks = chunker.split(content);
        for (int index = 0; index < chunks.size(); index++) {
            mapper.insertChunk(documentId, knowledgeBaseId, index, chunks.get(index));
        }
        // Milvus is optional; the deterministic document/chunk IDs allow controlled re-indexing.
        vectorStoreProvider.ifAvailable(store -> store.index(knowledgeBaseId, documentId, chunks));
        mapper.updateDocumentStatus(documentId, "READY", chunks.size(), null);
        return mapper.findDocuments(knowledgeBaseId).stream()
                .filter(item -> item.id().equals(documentId)).findFirst()
                .orElseThrow(() -> new IllegalStateException("Document was saved but could not be reloaded"));
    }

    public List<KnowledgeDocument> list(String knowledgeBaseId) {
        return mapper.findDocuments(knowledgeBaseId);
    }

    public List<String> searchRelevant(String knowledgeBaseId, String query) {
        if (query == null || query.isBlank()) {
            throw new IllegalArgumentException("请输入检索关键词");
        }
        MilvusKnowledgeVectorStore vectorStore = vectorStoreProvider.getIfAvailable();
        if (vectorStore != null) {
            return vectorStore.search(knowledgeBaseId, query.trim(), 5);
        }
        return mapper.searchChunks(knowledgeBaseId, query.trim(), 10).stream()
                .map(chunk -> "[document=" + chunk.documentId() + ", chunk=" + chunk.chunkIndex() + "] " + chunk.content())
                .toList();
    }

    public List<KnowledgeChunk> search(String knowledgeBaseId, String query) {
        if (query == null || query.isBlank()) {
            throw new IllegalArgumentException("请输入检索关键词");
        }
        return mapper.searchChunks(knowledgeBaseId, query.trim(), 10);
    }

    @Transactional
    public void delete(String knowledgeBaseId, String documentId) {
        if (mapper.deleteDocument(documentId, knowledgeBaseId) != 1) {
            throw new IllegalArgumentException("文档不存在或不属于当前知识库");
        }
        // Keep the vector index in sync with the relational source-of-truth document record.
        vectorStoreProvider.ifAvailable(store -> store.deleteDocument(knowledgeBaseId, documentId));
    }
}
