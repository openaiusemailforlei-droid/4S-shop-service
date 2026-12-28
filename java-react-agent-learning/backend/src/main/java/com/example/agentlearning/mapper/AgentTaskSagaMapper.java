package com.example.agentlearning.mapper;

import com.example.agentlearning.model.AgentTaskCompensation;
import com.example.agentlearning.model.AgentTaskEffect;
import com.example.agentlearning.model.InventoryReservation;
import org.apache.ibatis.annotations.Param;

import java.util.List;

/** MyBatis operations for idempotent Saga effects and their compensations. */
public interface AgentTaskSagaMapper {
    void insertReservation(@Param("taskId") String taskId, @Param("idempotencyKey") String idempotencyKey,
                           @Param("sku") String sku, @Param("quantity") int quantity);
    InventoryReservation findReservation(@Param("idempotencyKey") String idempotencyKey);
    int releaseReservation(@Param("idempotencyKey") String idempotencyKey);
    void insertEffect(@Param("taskId") String taskId, @Param("idempotencyKey") String idempotencyKey,
                      @Param("effectType") String effectType, @Param("effectPayload") String effectPayload);
    AgentTaskEffect findEffectById(@Param("effectId") long effectId);
    AgentTaskEffect findEffectByKey(@Param("idempotencyKey") String idempotencyKey);
    List<AgentTaskEffect> findEffects(@Param("taskId") String taskId);
    int markEffectCompensated(@Param("effectId") long effectId);
    void insertCompensation(@Param("taskId") String taskId, @Param("effectId") long effectId,
                            @Param("action") String action, @Param("status") String status,
                            @Param("errorMessage") String errorMessage);
    List<AgentTaskCompensation> findCompensations(@Param("taskId") String taskId);
}
