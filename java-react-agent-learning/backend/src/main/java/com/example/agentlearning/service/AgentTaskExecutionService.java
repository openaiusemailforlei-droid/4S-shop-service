package com.example.agentlearning.service;

import com.example.agentlearning.mapper.AgentTaskMapper;
import com.example.agentlearning.model.AgentTask;
import com.example.agentlearning.model.AgentTaskCheckpoint;
import com.example.agentlearning.model.AgentTaskEffect;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.scheduling.annotation.Async;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.Set;
import java.util.stream.Collectors;
import java.util.UUID;

/**
 * Executes a small resumable workflow to demonstrate checkpoints and Saga compensation.
 * The demo side effect is an idempotent PostgreSQL record; replace it with a real business adapter
 * when applying this pattern to orders, inventory, payments, or other enterprise operations.
 */
@Service
public class AgentTaskExecutionService {

    private static final Logger LOGGER = LoggerFactory.getLogger(AgentTaskExecutionService.class);
    private static final List<String> STEPS = List.of(
            "analyze_request", "prepare_plan", "apply_demo_effect", "verify_result"
    );

    private final AgentTaskMapper mapper;
    private final AgentTaskService taskService;
    private final long stepDelayMillis;

    public AgentTaskExecutionService(AgentTaskMapper mapper, AgentTaskService taskService,
                                     @Value("${agent.task.step-delay-ms:500}") long stepDelayMillis) {
        this.mapper = mapper;
        this.taskService = taskService;
        this.stepDelayMillis = Math.max(0, stepDelayMillis);
    }

    /** Starts work asynchronously; the worker can be safely re-entered after pause or restart. */
    @Async("agentTaskExecutor")
    public void execute(String taskId) {
        String claimToken = UUID.randomUUID().toString();
        boolean claimed = false;
        try {
            AgentTask task = mapper.findById(taskId);
            if (task == null) {
                return;
            }
            if ("PENDING".equals(task.status())) {
                task = taskService.transition(taskId, "start", null, "task-worker");
            }
            if (!"RUNNING".equals(task.status())) {
                return;
            }
            if (mapper.claimWorker(taskId, claimToken) != 1) {
                LOGGER.info("Task {} is already claimed by another worker", taskId);
                return;
            }
            claimed = true;

            Set<String> completedSteps = mapper.findCheckpoints(taskId).stream()
                    .filter(checkpoint -> "COMPLETED".equals(checkpoint.status()))
                    .map(AgentTaskCheckpoint::stepCode)
                    .collect(Collectors.toSet());

            for (int index = 0; index < STEPS.size(); index++) {
                task = mapper.findById(taskId);
                if (task == null || !"RUNNING".equals(task.status())) {
                    return;
                }

                String step = STEPS.get(index);
                if (completedSteps.contains(step)) {
                    continue;
                }

                if (mapper.updateCurrentStep(taskId, "RUNNING", step) != 1) {
                    return;
                }
                mapper.saveCheckpoint(taskId, step, index, "STARTED", "Step started");

                if ("apply_demo_effect".equals(step)) {
                    applyIdempotentEffect(task);
                    // This marker makes the first attempt fail once so compensation can be observed.
                    if (task.description().contains("[simulate-failure]")
                            && !hasCompletedCompensation(taskId)) {
                        throw new IllegalStateException("Simulated downstream failure after demo effect");
                    }
                }

                mapper.saveCheckpoint(taskId, step, index, "COMPLETED", "Step completed");
                pauseBetweenSteps();
            }

            task = mapper.findById(taskId);
            if (task != null && "RUNNING".equals(task.status())) {
                try {
                    taskService.transition(taskId, "complete", null, "task-worker");
                } catch (IllegalStateException stateChanged) {
                    AgentTask latest = mapper.findById(taskId);
                    if (latest != null && "RUNNING".equals(latest.status())) {
                        throw stateChanged;
                    }
                    // A user pause/cancel/approval transition won the race; do not compensate completed work.
                    LOGGER.info("Task {} state changed while worker was finishing", taskId);
                }
            }
        } catch (InterruptedException exception) {
            Thread.currentThread().interrupt();
            LOGGER.info("Task worker interrupted for task {}", taskId);
        } catch (RuntimeException exception) {
            LOGGER.error("Task {} failed; starting Saga compensation", taskId, exception);
            compensateDemoEffect(taskId);
            markFailedIfRunning(taskId, exception.getMessage());
        } finally {
            if (claimed) {
                mapper.releaseWorkerClaim(taskId, claimToken);
            }
        }
    }

    private void applyIdempotentEffect(AgentTask task) {
        String idempotencyKey = task.id() + ":demo-effect:v" + task.version();
        String effectPayload = "taskId=" + task.id() + ";description=" + sanitize(task.description());
        mapper.insertEffect(task.id(), idempotencyKey, "DEMO_RECORD", effectPayload);
    }

    private boolean hasCompletedCompensation(String taskId) {
        return mapper.hasCompletedCompensation(taskId);
    }

    private void compensateDemoEffect(String taskId) {
        List<AgentTaskEffect> effects = mapper.findEffects(taskId);
        for (AgentTaskEffect effect : effects) {
            if (!"APPLIED".equals(effect.status())) {
                continue;
            }
            mapper.insertCompensation(taskId, effect.id(), "mark_demo_effect_compensated");
            mapper.markEffectCompensated(effect.id());
            mapper.completeCompensation(effect.id());
        }
    }

    private void markFailedIfRunning(String taskId, String reason) {
        AgentTask current = mapper.findById(taskId);
        if (current != null && "RUNNING".equals(current.status())) {
            try {
                taskService.transition(taskId, "fail", reason, "task-worker");
                mapper.saveCheckpoint(taskId, current.currentStep(), stepOrder(current.currentStep()),
                        "FAILED", reason == null ? "Task failed" : reason);
            } catch (RuntimeException transitionException) {
                LOGGER.warn("Could not mark task {} as failed because its state changed", taskId);
            }
        }
    }

    private int stepOrder(String stepCode) {
        int index = STEPS.indexOf(stepCode);
        return index < 0 ? 0 : index;
    }

    private void pauseBetweenSteps() throws InterruptedException {
        if (stepDelayMillis > 0) {
            Thread.sleep(stepDelayMillis);
        }
    }

    private String sanitize(String value) {
        return value.replace("\n", " ").replace("\r", " ").replace(";", ",");
    }
}
