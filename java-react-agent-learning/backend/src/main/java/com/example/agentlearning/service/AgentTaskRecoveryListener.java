package com.example.agentlearning.service;

import com.example.agentlearning.mapper.AgentTaskMapper;
import com.example.agentlearning.model.AgentTask;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.context.event.ApplicationReadyEvent;
import org.springframework.context.event.EventListener;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

/**
 * Reschedules RUNNING tasks with no active lease or an expired lease.
 * Worker claims are atomic in PostgreSQL, so multiple application instances can poll safely.
 */
@Component
public class AgentTaskRecoveryListener {

    private static final Logger LOGGER = LoggerFactory.getLogger(AgentTaskRecoveryListener.class);

    private final AgentTaskMapper taskMapper;
    private final AgentTaskExecutionService executionService;

    public AgentTaskRecoveryListener(AgentTaskMapper taskMapper,
                                     AgentTaskExecutionService executionService) {
        this.taskMapper = taskMapper;
        this.executionService = executionService;
    }

    @EventListener(ApplicationReadyEvent.class)
    public void recoverOnStartup() {
        scheduleRecoverableTasks();
    }

    @Scheduled(fixedDelayString = "${agent.task.recovery-interval-ms:30000}")
    public void recoverExpiredLeases() {
        scheduleRecoverableTasks();
    }

    private void scheduleRecoverableTasks() {
        for (AgentTask task : taskMapper.findRecoverableTasks()) {
            LOGGER.info("Scheduling task recovery for {}", task.id());
            executionService.execute(task.id());
        }
    }
}
