package com.example.agentlearning.service;

import com.example.agentlearning.mapper.LearningModuleMapper;
import com.example.agentlearning.model.LearningModule;
import org.springframework.stereotype.Service;

import java.util.List;

/** Business service for learning content. */
@Service
public class LearningModuleService {

    private final LearningModuleMapper learningModuleMapper;

    public LearningModuleService(LearningModuleMapper learningModuleMapper) {
        this.learningModuleMapper = learningModuleMapper;
    }

    public List<LearningModule> findAll() {
        return learningModuleMapper.findAll();
    }

    public LearningModule findByCode(String code) {
        LearningModule module = learningModuleMapper.findByCode(code);
        if (module == null) {
            throw new IllegalArgumentException("Learning module not found: " + code);
        }
        return module;
    }
}
