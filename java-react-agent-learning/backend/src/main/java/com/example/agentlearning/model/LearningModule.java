package com.example.agentlearning.model;

/** A learning unit displayed in the React learning dashboard. */
public record LearningModule(
        Long id,
        String code,
        String title,
        String category,
        String summary,
        String difficulty,
        Integer estimatedMinutes,
        Integer sortOrder
) {
}
