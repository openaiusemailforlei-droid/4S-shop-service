package com.example.agentlearning.mapper;

import com.example.agentlearning.model.AgentTask;
import com.example.agentlearning.model.AgentTaskCheckpoint;
import com.example.agentlearning.model.AgentTaskEffect;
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

    /** Locks one runnable task row without blocking other worker instances. */
    AgentTask findNextRunnableForUpdate();
    List<AgentTask> findRecoverableTasks();

    int claimWorker(@Param("taskId") String taskId, @Param("claimToken") String claimToken);
    int releaseWorkerClaim(@Param("taskId") String taskId, @Param("claimToken") String claimToken);\n    int renewWorkerClaim(@Param("taskId") String taskId, @Param("claimToken") String claimToken);

    List<AgentTaskCheckpoint> findCheckpoints(@Param("taskId") String taskId);

    void saveCheckpoint(@Param("taskId") String taskId, @Param("stepCode") String stepCode,
                        @Param("stepOrder") int stepOrder, @Param("status") String status,
                        @Param("output") String output);

    int updateCurrentStep(@Param("taskId") String taskId, @Param("expectedStatus") String expectedStatus,
                          @Param("stepCode") String stepCode);

    void insertEffect(@Param("taskId") String taskId, @Param("idempotencyKey") String idempotencyKey,
                      @Param("effectType") String effectType, @Param("effectPayload") String effectPayload);

    AgentTaskEffect findEffectByKey(@Param("idempotencyKey") String idempotencyKey);

    void insertCompensation(@Param("taskId") String taskId, @Param("effectId") Long effectId,
                            @Param("action") String action);

    void completeCompensation(@Param("effectId") Long effectId);

    void markEffectCompensated(@Param("effectId") Long effectId);

    List<AgentTaskEffect> findEffects(@Param("taskId") String taskId);

    boolean hasCompletedCompensation(@Param("taskId") String taskId);
}
