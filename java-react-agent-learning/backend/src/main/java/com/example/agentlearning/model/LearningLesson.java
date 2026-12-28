package com.example.agentlearning.model;

/** Detailed lesson content associated with a learning module. */
public record LearningLesson(
        Long id,
        String moduleCode,
        String lessonTitle,
        String learningObjectives,
        String keyConcepts,
        String executionFlow,
        String codeExample,
        String interviewQuestion,
        String interviewAnswer
) {
}
