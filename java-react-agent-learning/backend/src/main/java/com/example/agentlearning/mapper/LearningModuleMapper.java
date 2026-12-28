package com.example.agentlearning.mapper;

import com.example.agentlearning.model.LearningModule;
import org.apache.ibatis.annotations.Param;

import java.util.List;

/** MyBatis mapper for learning module queries. */
public interface LearningModuleMapper {

    List<LearningModule> findAll();

    LearningModule findByCode(@Param("code") String code);
}
