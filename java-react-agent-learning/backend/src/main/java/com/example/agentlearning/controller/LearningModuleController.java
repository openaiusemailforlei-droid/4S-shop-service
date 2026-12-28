package com.example.agentlearning.controller;

import com.example.agentlearning.model.LearningModule;
import com.example.agentlearning.service.LearningModuleService;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;

/** REST endpoints used by the learning dashboard. */
@RestController
@RequestMapping("/api/learning/modules")
public class LearningModuleController {

    private final LearningModuleService learningModuleService;

    public LearningModuleController(LearningModuleService learningModuleService) {
        this.learningModuleService = learningModuleService;
    }

    @GetMapping
    public List<LearningModule> findAll() {
        return learningModuleService.findAll();
    }

    @GetMapping("/{code}")
    public LearningModule findByCode(@PathVariable String code) {
        return learningModuleService.findByCode(code);
    }
}
