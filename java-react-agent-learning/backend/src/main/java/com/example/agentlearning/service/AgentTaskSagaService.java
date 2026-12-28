package com.example.agentlearning.service;

import com.example.agentlearning.mapper.AgentTaskMapper;
import com.example.agentlearning.mapper.AgentTaskSagaMapper;
import com.example.agentlearning.model.AgentTask;
import com.example.agentlearning.model.AgentTaskCompensation;
import com.example.agentlearning.model.AgentTaskEffect;
import com.example.agentlearning.model.InventoryReservation;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;

/**
 * Demonstrates a reversible Saga step using a real PostgreSQL reservation record.
 * The idempotency key protects retries; compensation is persisted and repeat-safe.
 */
@Service
public class AgentTaskSagaService {

    private final AgentTaskMapper taskMapper;
    private final AgentTaskSagaMapper sagaMapper;

    public AgentTaskSagaService(AgentTaskMapper taskMapper, AgentTaskSagaMapper sagaMapper) {
        this.taskMapper = taskMapper;
        this.sagaMapper = sagaMapper;
    }

    @Transactional
    public AgentTaskEffect reserveInventory(String taskId, String idempotencyKey, String sku, int quantity) {
        AgentTask task = requireTask(taskId);
        if (!"RUNNING".equals(task.status())) {
            throw new IllegalStateException("只有 RUNNING 任务可以执行 Saga 副作用");
        }
        if (idempotencyKey == null || !idempotencyKey.matches("[a-zA-Z0-9:_-]{8,160}")) {
            throw new IllegalArgumentException("幂等键长度必须为 8 到 160，且仅允许字母、数字、冒号、下划线和连字符");
        }
        if (sku == null || !sku.matches("[a-zA-Z0-9._-]{1,100}") || quantity <= 0 || quantity > 100_000) {
            throw new IllegalArgumentException("SKU 或库存数量不合法");
        }

        String payload = "{\"sku\":\"" + sku + "\",\"quantity\":" + quantity + "}";
        sagaMapper.insertReservation(taskId, idempotencyKey, sku, quantity);
        InventoryReservation reservation = sagaMapper.findReservation(idempotencyKey);
        if (reservation == null || !taskId.equals(reservation.taskId())
                || !sku.equals(reservation.sku()) || quantity != reservation.quantity()) {
            throw new IllegalStateException("幂等键已被其他库存操作使用，不能复用不同参数");
        }
        sagaMapper.insertEffect(taskId, idempotencyKey, "RESERVE_INVENTORY", payload);
        AgentTaskEffect effect = sagaMapper.findEffectByKey(idempotencyKey);
        if (effect == null || !taskId.equals(effect.taskId()) || !"RESERVE_INVENTORY".equals(effect.effectType())) {
            throw new IllegalStateException("Saga effect ledger mismatch");
        }
        return effect;
    }

    @Transactional
    public AgentTaskEffect compensate(String taskId, long effectId) {
        AgentTask task = requireTask(taskId);
        if (!"FAILED".equals(task.status())) {
            throw new IllegalStateException("只有 FAILED 任务允许人工执行 Saga 补偿");
        }
        AgentTaskEffect effect = sagaMapper.findEffectById(effectId);
        if (effect == null || !taskId.equals(effect.taskId())) {
            throw new IllegalArgumentException("Saga effect 不存在或不属于当前任务");
        }
        if ("COMPENSATED".equals(effect.status())) {
            return effect;
        }
        if (!"RESERVE_INVENTORY".equals(effect.effectType())) {
            throw new IllegalStateException("当前没有注册该 effectType 的补偿处理器");
        }

        InventoryReservation reservation = sagaMapper.findReservation(effect.idempotencyKey());
        if (reservation == null) {
            throw new IllegalStateException("库存预留记录不存在，无法执行补偿");
        }
        if ("RESERVED".equals(reservation.status())) {
            sagaMapper.releaseReservation(effect.idempotencyKey());
        }
        sagaMapper.markEffectCompensated(effectId);
        sagaMapper.insertCompensation(taskId, effectId, "RELEASE_INVENTORY", "COMPLETED", null);
        return sagaMapper.findEffectById(effectId);
    }

    public List<AgentTaskEffect> effects(String taskId) {
        requireTask(taskId);
        return sagaMapper.findEffects(taskId);
    }

    public List<AgentTaskCompensation> compensations(String taskId) {
        requireTask(taskId);
        return sagaMapper.findCompensations(taskId);
    }

    private AgentTask requireTask(String taskId) {
        AgentTask task = taskMapper.findById(taskId);
        if (task == null) throw new IllegalArgumentException("任务不存在: " + taskId);
        return task;
    }
}
