package com.example.agentlearning.service;

import com.example.agentlearning.dto.RetrievalEvaluationRequest;
import com.example.agentlearning.mapper.RagEvaluationCaseMapper;
import com.example.agentlearning.model.RagEvaluationCase;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.Arrays;
import java.util.Locale;

/**
 * Transparent lexical evaluation baseline.
 * This is a deterministic smoke test, not an LLM-as-a-judge quality score.
 */
@Service
public class RetrievalEvaluationService {

    private final KnowledgeService knowledgeService;
    private final RagEvaluationCaseMapper evaluationCaseMapper;

    public RetrievalEvaluationService(KnowledgeService knowledgeService,
                                      RagEvaluationCaseMapper evaluationCaseMapper) {
        this.knowledgeService = knowledgeService;
        this.evaluationCaseMapper = evaluationCaseMapper;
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

    /** Runs every enabled case in a fixed dataset version and returns aggregate recall. */
    public GoldenDatasetResult runGoldenDataset(String knowledgeBaseId, String datasetVersion) {
        if (datasetVersion == null || !datasetVersion.matches("[a-zA-Z0-9._-]{1,50}")) {
            throw new IllegalArgumentException("评估数据集版本格式不合法");
        }
        List<RagEvaluationCase> cases = evaluationCaseMapper.findEnabledByVersion(
                knowledgeBaseId, datasetVersion);
        if (cases.isEmpty()) {
            throw new IllegalArgumentException("指定版本没有可执行的 Golden Dataset 用例");
        }

        List<EvaluationResult> results = cases.stream()
                .map(testCase -> {
                    List<String> expectedTerms = Arrays.stream(testCase.expectedTerms().split(","))
                            .map(String::trim)
                            .filter(term -> !term.isBlank())
                            .toList();
                    return evaluate(knowledgeBaseId,
                            new RetrievalEvaluationRequest(testCase.queryText(), expectedTerms));
                })
                .toList();
        double averageRecall = results.stream()
                .mapToDouble(EvaluationResult::expectedTermRecall)
                .average().orElse(0);
        long passedCases = results.stream()
                .filter(result -> result.expectedTermRecall() >= 0.8)
                .count();
        return new GoldenDatasetResult(datasetVersion, results.size(), passedCases,
                averageRecall, results);
    }

    public record EvaluationResult(String query, int retrievedPassageCount,
                                   List<String> expectedTerms, List<String> matchedTerms,
                                   double expectedTermRecall, List<String> passages) {
    }

    public record GoldenDatasetResult(String datasetVersion, int totalCases,
                                      long passedCases, double averageRecall,
                                      List<EvaluationResult> cases) {
    }
}
