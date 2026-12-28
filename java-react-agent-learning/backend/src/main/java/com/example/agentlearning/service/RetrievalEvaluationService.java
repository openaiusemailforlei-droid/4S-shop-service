package com.example.agentlearning.service;

import com.example.agentlearning.dto.RetrievalEvaluationRequest;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.Locale;

/**
 * Transparent lexical evaluation baseline.
 * This is a deterministic smoke test, not an LLM-as-a-judge quality score.
 */
@Service
public class RetrievalEvaluationService {

    private final KnowledgeService knowledgeService;

    public RetrievalEvaluationService(KnowledgeService knowledgeService) {
        this.knowledgeService = knowledgeService;
    }

    public EvaluationResult evaluate(String knowledgeBaseId, RetrievalEvaluationRequest request) {
        List<String> passages = knowledgeService.searchRelevant(knowledgeBaseId, request.query());
        List<String> normalizedPassages = passages.stream()
                .map(value -> value.toLowerCase(Locale.ROOT)).toList();
        List<String> matched = request.expectedTerms().stream()
                .filter(term -> normalizedPassages.stream()
                        .anyMatch(passage -> passage.contains(term.toLowerCase(Locale.ROOT))))
                .toList();
        double recall = (double) matched.size() / request.expectedTerms().size();
        return new EvaluationResult(request.query(), passages.size(), request.expectedTerms(),
                matched, recall, passages);
    }

    public record EvaluationResult(String query, int retrievedPassageCount,
                                   List<String> expectedTerms, List<String> matchedTerms,
                                   double expectedTermRecall, List<String> passages) {
    }
}
