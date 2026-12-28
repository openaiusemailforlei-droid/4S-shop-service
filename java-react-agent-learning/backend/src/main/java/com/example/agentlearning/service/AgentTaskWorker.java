package com.example.agentlearning.service;

import com.example.agentlearning.mapper.AgentTaskMapper;
import com.example.agentlearning.model.AgentTask;
import com.example.agentlearning.model.AgentTaskCheckpoint;
import com.example.agentlearning.model.AgentTaskEffect;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.scheduling.annotation.Scheduled;
import io.micrometer.observation.Observation;
import io.micrometer.observation.ObservationRegistry;
import org.springframework.stereotype.Component;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.support.TransactionTemplate;

import java.util.List;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ConcurrentMap;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Checkpointed learning worker with database leases and Saga compensation. */
@Component
public class AgentTaskWorker {

    private static final Logger LOGGER = LoggerFactory.getLogger(AgentTaskWorker.class);
    private static final List<String> STEPS = List.of("prepare_context", "execute_task", "finalize_task");
    private static final Pattern RESERVATION_MARKER = Pattern.compile("\\[reserve:([A-Za-z0-9._-]+):(\\d+)]");

    private final AgentTaskMapper taskMapper;
    private final AgentTaskSagaService sagaService;
    private final TransactionTemplate transactionTemplate;
    private final ObservationRegistry observationRegistry;
    private final ConcurrentMap<String, String> activeClaims = new ConcurrentHashMap<>();

    public AgentTaskWorker(AgentTaskMapper taskMapper, AgentTaskSagaService sagaService,
                           PlatformTransactionManager transactionManager,
                           ObservationRegistry observationRegistry) {
        this.taskMapper = taskMapper;
        this.sagaService = sagaService;
        this.transactionTemplate = new TransactionTemplate(transactionManager);
        this.observationRegistry = observationRegistry;
    }

    /** Claims at most one task per poll; SKIP LOCKED and an expiring lease support multiple instances. */
    @Scheduled(fixedDelayString = "${agent.task-worker.poll-interval-ms:2000}")
    public void poll() {
        WorkerClaim claim = transactionTemplate.execute(status -> claimNext());
        if (claim == null) return;
        activeClaims.put(claim.task().id(), claim.claimToken());
        try {
            processOneStep(claim.task());
        } catch (RuntimeException exception) {
            AgentTask latest = taskMapper.findById(claim.task().id());
            if (latest != null) {
                failTask(latest, latest.currentStep(), exception.getMessage());
            }
        } finally {
            activeClaims.remove(claim.task().id(), claim.claimToken());
            taskMapper.releaseWorkerClaim(claim.task().id(), claim.claimToken());
        }
    }

    /** Refreshes leases while a long-running step is still active on this instance. */
    @Scheduled(fixedDelayString = "${agent.task-worker.lease-renew-interval-ms:30000}")
    public void renewActiveClaims() {
        activeClaims.forEach((taskId, claimToken) -> {
            int renewed = taskMapper.renewWorkerClaim(taskId, claimToken);
            if (renewed != 1) {
                LOGGER.warn("Worker lease renewal lost for task {}", taskId);
            }
        });
    }

    private WorkerClaim claimNext() {
        AgentTask candidate = taskMapper.findNextRunnableForUpdate();
        if (candidate == null) return null;
        String token = UUID.randomUUID().toString();
        if (taskMapper.claimWorker(candidate.id(), token) != 1) return null;
        return new WorkerClaim(taskMapper.findById(candidate.id()), token);
    }

    /** Executes one incomplete step and persists the checkpoint before releasing the lease. */
    private void processOneStep(AgentTask task) {
        Observation.createNotStarted("agent.task.worker.step", observationRegistry)
                .lowCardinalityKeyValue("workflow", "checkpointed-task")
                .observe(() -> processOneStepInternal(task));
    }

    private void processOneStepInternal(AgentTask task) {
        AgentTask current = taskMapper.findById(task.id());
        if (current == null || !"RUNNING".equals(current.status())) return;

        List<AgentTaskCheckpoint> checkpoints = taskMapper.findCheckpoints(task.id());
        String nextStep = STEPS.stream()
                .filter(step -> checkpoints.stream().noneMatch(checkpoint ->
                        step.equals(checkpoint.stepCode()) && "COMPLETED".equals(checkpoint.status())))
                .findFirst().orElse(null);

        if (nextStep == null) {
            taskMapper.transition(task.id(), "RUNNING", "SUCCEEDED", "completed", null);
            return;
        }

        int stepOrder = STEPS.indexOf(nextStep);
        AgentTaskCheckpoint previousCheckpoint = checkpoints.stream()
                .filter(item -> nextStep.equals(item.stepCode()))
                .findFirst().orElse(null);
        // A STARTED checkpoint means the process may have crashed after a side effect.
        // Reuse its attempt ID. A FAILED checkpoint means the previous attempt was compensated,
        // so a manual retry must receive a new idempotency key.
        String attemptId = resolveAttemptId(previousCheckpoint);
        if (taskMapper.updateCurrentStep(task.id(), "RUNNING", nextStep) != 1) {
            return;
        }
        taskMapper.saveCheckpoint(task.id(), nextStep, stepOrder, "STARTED", attemptId);

        String output;
        try {
            if ("prepare_context".equals(nextStep)) {
                output = "Task description validated; execution context prepared.";
            } else if ("execute_task".equals(nextStep)) {
                output = executeTaskStep(task, attemptId);
            } else {
                output = "Workflow steps are ready to be finalized.";
            }
        } catch (RuntimeException exception) {
            // Record the actual failing step so retry can resume that step instead of repeating earlier work.
            failTask(task, nextStep, exception.getMessage());
            return;
        }

        taskMapper.saveCheckpoint(task.id(), nextStep, stepOrder, "COMPLETED", output);
        LOGGER.info("Task {} completed checkpoint {}", task.id(), nextStep);
    }

    /**
     * Reuses the attempt key after a process crash, but creates a fresh key after a
     * recorded failure because the previous attempt's Saga effects may be compensated.
     */
    static String resolveAttemptId(AgentTaskCheckpoint checkpoint) {
        if (checkpoint != null && "STARTED".equals(checkpoint.status())
                && checkpoint.output() != null && !checkpoint.output().isBlank()) {
            return checkpoint.output();
        }
        return (checkpoint == null ? "first:" : "retry:") + UUID.randomUUID();
    }

    private String executeTaskStep(AgentTask task, String attemptId) {
        Matcher matcher = RESERVATION_MARKER.matcher(task.description());
        if (matcher.find()) {
            String sku = matcher.group(1);
            int quantity = Integer.parseInt(matcher.group(2));
            String key = task.id() + ":execute_task:" + attemptId + ":" + sku;
            AgentTaskEffect effect = sagaService.reserveInventory(task.id(), key, sku, quantity);
            if (effect == null) throw new IllegalStateException("Inventory reservation did not return an effect");
        }
        if (task.description().contains("[simulate-failure]") && attemptId.startsWith("first:")) {
            throw new SimulatedTaskFailure("Simulated failure after the reversible effect was applied.");
        }
        return "Business step executed. Reversible effects are recorded with idempotency keys.";
    }

    private void failTask(AgentTask task, String stepCode, String reason) {
        try {
            taskMapper.saveCheckpoint(task.id(), stepCode, Math.max(0, STEPS.indexOf(stepCode)),
                    "FAILED", reason == null ? "Unknown worker error" : reason);
            taskMapper.transition(task.id(), "RUNNING", "FAILED", stepCode,
                    reason == null ? "Unknown worker error" : reason);
            for (AgentTaskEffect effect : sagaService.effects(task.id())) {
                if ("APPLIED".equals(effect.status())) sagaService.compensate(task.id(), effect.id());
            }
        } catch (RuntimeException exception) {
            LOGGER.error("Task {} failed and compensation also failed", task.id(), exception);
        }
    }

    private record WorkerClaim(AgentTask task, String claimToken) { }

    private static final class SimulatedTaskFailure extends RuntimeException {
        private SimulatedTaskFailure(String message) { super(message); }
    }
}
