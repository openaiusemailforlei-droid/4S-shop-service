package com.example.agentlearning.mapper;

import com.example.agentlearning.model.LearningLesson;
import org.apache.ibatis.annotations.Param;

/** MyBatis mapper for lesson details. */
public interface LearningLessonMapper {

    LearningLesson findByModuleCode(@Param("moduleCode") String moduleCode);
}
