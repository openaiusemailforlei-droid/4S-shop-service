package com.example.agentlearning.service;

import com.example.agentlearning.model.AgentTaskCheckpoint;
import org.junit.jupiter.api.Test;

import static org.assertj.core.api.Assertions.assertThat;

/** Tests stable attempt IDs for restart-safe side effects and explicit retries. */
class AgentTaskWorkerTest {

    @Test
    void shouldReuseStartedAttemptAfterWorkerRestart() {
        AgentTaskCheckpoint started = checkpoint("STARTED", "first:stable-attempt");

        assertThat(AgentTaskWorker.resolveAttemptId(started)).isEqualTo("first:stable-attempt");
    }

    @Test
    void shouldCreateNewAttemptAfterFailedAttemptWasCompensated() {
        AgentTaskCheckpoint failed = checkpoint("FAILED", "previous failure");

        String retryAttempt = AgentTaskWorker.resolveAttemptId(failed);

        assertThat(retryAttempt).startsWith("retry:");
        assertThat(retryAttempt).isNotEqualTo("previous failure");
    }

    @Test
    void shouldCreateFirstAttemptWhenNoCheckpointExists() {
        assertThat(AgentTaskWorker.resolveAttemptId(null)).startsWith("first:");
    }

    private AgentTaskCheckpoint checkpoint(String status, String output) {
        return new AgentTaskCheckpoint(1L, "task-1", "execute_task",
                1, status, output, null);
    }
}
