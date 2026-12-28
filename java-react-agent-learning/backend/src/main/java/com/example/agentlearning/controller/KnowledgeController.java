package com.example.agentlearning.controller;

import com.example.agentlearning.model.KnowledgeChunk;
import com.example.agentlearning.model.KnowledgeDocument;
import com.example.agentlearning.service.KnowledgeService;
import org.springframework.http.MediaType;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.util.List;

/** Knowledge-base upload, listing, keyword search, and delete endpoints. */
@RestController
@RequestMapping("/api/knowledge")
public class KnowledgeController {

    private final KnowledgeService knowledgeService;

    public KnowledgeController(KnowledgeService knowledgeService) {
        this.knowledgeService = knowledgeService;
    }

    @PostMapping(value = "/{knowledgeBaseId}/documents", consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
    public KnowledgeDocument upload(@PathVariable String knowledgeBaseId,
                                    @RequestPart("file") MultipartFile file) throws IOException {
        return knowledgeService.upload(knowledgeBaseId, file);
    }

    @GetMapping("/{knowledgeBaseId}/documents")
    public List<KnowledgeDocument> list(@PathVariable String knowledgeBaseId) {
        return knowledgeService.list(knowledgeBaseId);
    }

    @GetMapping("/{knowledgeBaseId}/search")
    public List<KnowledgeChunk> search(@PathVariable String knowledgeBaseId, @RequestParam String q) {
        return knowledgeService.search(knowledgeBaseId, q);
    }

    @DeleteMapping("/{knowledgeBaseId}/documents/{documentId}")
    public void delete(@PathVariable String knowledgeBaseId, @PathVariable String documentId) {
        knowledgeService.delete(knowledgeBaseId, documentId);
    }
}
