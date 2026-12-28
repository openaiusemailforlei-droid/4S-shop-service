package com.example.agentlearning.mapper;

import com.example.agentlearning.model.AgentTask;
import org.apache.ibatis.annotations.Param;

import java.util.List;

/** MyBatis mapper for task state and human approval records. */
public interface AgentTaskMapper {
    void insert(@Param("task") AgentTask task);
    List<AgentTask> findAll();
    AgentTask findById(@Param("id") String id);
    int transition(@Param("id") String id, @Param("expectedStatus") String expectedStatus,
                   @Param("newStatus") String newStatus, @Param("step") String step,
                   @Param("failureReason") String failureReason);
    void insertApproval(@Param("taskId") String taskId, @Param("decision") String decision,
                        @Param("comment") String comment, @Param("decidedBy") String decidedBy);
}
