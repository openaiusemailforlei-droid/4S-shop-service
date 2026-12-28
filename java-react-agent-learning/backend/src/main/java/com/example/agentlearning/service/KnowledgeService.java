package com.example.agentlearning.service;

import com.example.agentlearning.mapper.KnowledgeMapper;
import com.example.agentlearning.model.KnowledgeChunk;
import com.example.agentlearning.model.KnowledgeDocument;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

/**
 * Text-first knowledge ingestion pipeline.
 * This initial implementation deliberately supports text/Markdown files only; PDF and Office
 * parsing will be connected to a document parser service rather than silently mis-reading bytes.
 */
@Service
public class KnowledgeService {

    private static final int CHUNK_SIZE = 900;
    private static final int CHUNK_OVERLAP = 120;
    private static final long MAX_FILE_SIZE = 2 * 1024 * 1024;

    private final KnowledgeMapper mapper;

    public KnowledgeService(KnowledgeMapper mapper) {
        this.mapper = mapper;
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
            throw new IllegalArgumentException("当前文本文件上限为 2 MB");
        }
        String name = file.getOriginalFilename() == null ? "upload.txt" : file.getOriginalFilename();
        String lowerName = name.toLowerCase();
        if (!(lowerName.endsWith(".txt") || lowerName.endsWith(".md") || lowerName.endsWith(".markdown"))) {
            throw new IllegalArgumentException("当前版本只接受 TXT / MD 文件。PDF、Word 请等待接入 LlamaParse 文档解析服务。");
        }

        String content = new String(file.getBytes(), StandardCharsets.UTF_8).trim();
        if (content.isBlank()) {
            throw new IllegalArgumentException("文件内容为空");
        }

        String documentId = UUID.randomUUID().toString();
        KnowledgeDocument document = new KnowledgeDocument(documentId, knowledgeBaseId, name,
                file.getContentType() == null ? "text/plain" : file.getContentType(),
                "PROCESSING", 0, null, null);
        mapper.insertDocument(document);

        List<String> chunks = splitIntoChunks(content);
        for (int index = 0; index < chunks.size(); index++) {
            mapper.insertChunk(documentId, knowledgeBaseId, index, chunks.get(index));
        }
        mapper.updateDocumentStatus(documentId, "READY", chunks.size(), null);
        return mapper.findDocuments(knowledgeBaseId).stream()
                .filter(item -> item.id().equals(documentId)).findFirst()
                .orElseThrow(() -> new IllegalStateException("Document was saved but could not be reloaded"));
    }

    public List<KnowledgeDocument> list(String knowledgeBaseId) {
        return mapper.findDocuments(knowledgeBaseId);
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
    }

    /** Splits text with a fixed overlap so concepts near a boundary are less likely to be lost. */
    private List<String> splitIntoChunks(String content) {
        List<String> chunks = new ArrayList<>();
        int start = 0;
        while (start < content.length()) {
            int end = Math.min(start + CHUNK_SIZE, content.length());
            if (end < content.length()) {
                int paragraphBoundary = content.lastIndexOf("\n", end);
                if (paragraphBoundary > start + CHUNK_SIZE / 2) {
                    end = paragraphBoundary;
                }
            }
            chunks.add(content.substring(start, end).trim());
            if (end == content.length()) {
                break;
            }
            start = Math.max(start + 1, end - CHUNK_OVERLAP);
        }
        return chunks.stream().filter(chunk -> !chunk.isBlank()).toList();
    }
}
