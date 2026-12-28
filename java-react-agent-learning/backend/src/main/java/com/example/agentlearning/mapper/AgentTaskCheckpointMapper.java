package com.example.agentlearning.mapper;

import com.example.agentlearning.model.AgentTaskCheckpoint;
import org.apache.ibatis.annotations.Param;

import java.util.List;

/** MyBatis contract for durable task step checkpoints. */
public interface AgentTaskCheckpointMapper {
    void upsert(@Param("taskId") String taskId, @Param("stepCode") String stepCode,
                @Param("stepOrder") int stepOrder, @Param("status") String status,
                @Param("output") String output);
    List<AgentTaskCheckpoint> findByTaskId(@Param("taskId") String taskId);
    AgentTaskCheckpoint findLatest(@Param("taskId") String taskId);
}
