package com.example.agentlearning.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotEmpty;

import java.util.List;

/** Small retrieval evaluation request with known expected terms. */
public record RetrievalEvaluationRequest(
        @NotBlank(message = "请输入检索问题") String query,
        @NotEmpty(message = "至少提供一个期望命中词") List<@NotBlank String> expectedTerms
) {
}
