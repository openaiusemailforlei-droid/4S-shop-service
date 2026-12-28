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

    @GetMapping("/golden/{knowledgeBaseId}/{datasetVersion}")
    public RetrievalEvaluationService.GoldenDatasetResult runGoldenDataset(
            @PathVariable String knowledgeBaseId,
            @PathVariable String datasetVersion) {
        return evaluationService.runGoldenDataset(knowledgeBaseId, datasetVersion);
    }

    @PostMapping("/retrieval/{knowledgeBaseId}")
    public RetrievalEvaluationService.EvaluationResult evaluate(
            @PathVariable String knowledgeBaseId,
            @Valid @RequestBody RetrievalEvaluationRequest request) {
        return evaluationService.evaluate(knowledgeBaseId, request);
    }
}
