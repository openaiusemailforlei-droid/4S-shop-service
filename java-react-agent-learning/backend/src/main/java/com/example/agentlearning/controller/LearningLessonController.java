package com.example.agentlearning.controller;

import com.example.agentlearning.model.LearningLesson;
import com.example.agentlearning.service.LearningLessonService;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/** REST endpoint for an individual technical lesson. */
@RestController
@RequestMapping("/api/learning/lessons")
public class LearningLessonController {

    private final LearningLessonService learningLessonService;

    public LearningLessonController(LearningLessonService learningLessonService) {
        this.learningLessonService = learningLessonService;
    }

    @GetMapping("/{moduleCode}")
    public LearningLesson findByModuleCode(@PathVariable String moduleCode) {
        return learningLessonService.findByModuleCode(moduleCode);
    }
}
