package com.example.agentlearning.service;

import com.example.agentlearning.model.AgentTask;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.context.event.ApplicationReadyEvent;
import org.springframework.context.event.EventListener;
import org.springframework.stereotype.Component;

/**
 * Resumes tasks that were RUNNING when the previous application process stopped.
 * The worker skips completed checkpoints and uses idempotency keys for its demo side effect.
 */
@Component
public class AgentTaskRecoveryListener {

    private static final Logger LOGGER = LoggerFactory.getLogger(AgentTaskRecoveryListener.class);

    private final AgentTaskService taskService;
    private final AgentTaskExecutionService executionService;

    public AgentTaskRecoveryListener(AgentTaskService taskService,
                                     AgentTaskExecutionService executionService) {
        this.taskService = taskService;
        this.executionService = executionService;
    }

    @EventListener(ApplicationReadyEvent.class)
    public void recoverRunningTasks() {
        for (AgentTask task : taskService.findAll()) {
            if ("RUNNING".equals(task.status())) {
                LOGGER.info("Scheduling recovery for task {}", task.id());
                executionService.execute(task.id());
            }
        }
    }
}
