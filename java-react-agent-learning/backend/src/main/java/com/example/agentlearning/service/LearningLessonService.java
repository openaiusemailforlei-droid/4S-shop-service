package com.example.agentlearning.service;

import com.example.agentlearning.mapper.LearningLessonMapper;
import com.example.agentlearning.model.LearningLesson;
import org.springframework.stereotype.Service;

/** Retrieves the lesson content that accompanies each technical module. */
@Service
public class LearningLessonService {

    private final LearningLessonMapper learningLessonMapper;

    public LearningLessonService(LearningLessonMapper learningLessonMapper) {
        this.learningLessonMapper = learningLessonMapper;
    }

    public LearningLesson findByModuleCode(String moduleCode) {
        LearningLesson lesson = learningLessonMapper.findByModuleCode(moduleCode);
        if (lesson == null) {
            throw new IllegalArgumentException("Lesson content not found: " + moduleCode);
        }
        return lesson;
    }
}
