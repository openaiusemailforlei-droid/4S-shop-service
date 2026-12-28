package com.example.agentlearning.controller;

import com.example.agentlearning.dto.RetrievalEvaluationRequest;
import com.example.agentlearning.service.RetrievalEvaluationService;
import jakarta.validation.Valid;
import org.springframework.web.bind.annotation.*;

/** Retrieval quality smoke-test endpoint. */
@RestController
@RequestMapping("/api/evaluation")
public class EvaluationController {

    private final RetrievalEvaluationService evaluationService;

    public EvaluationController(RetrievalEvaluationService evaluationService) {
        this.evaluationService = evaluationService;
    }

    @PostMapping("/retrieval/{knowledgeBaseId}")
    public RetrievalEvaluationService.EvaluationResult evaluate(
            @PathVariable String knowledgeBaseId,
            @Valid @RequestBody RetrievalEvaluationRequest request) {
        return evaluationService.evaluate(knowledgeBaseId, request);
    }
}
