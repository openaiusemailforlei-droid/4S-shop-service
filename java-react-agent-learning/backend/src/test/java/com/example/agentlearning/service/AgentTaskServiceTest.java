package com.example.agentlearning.service;

import com.example.agentlearning.mapper.AgentTaskMapper;
import com.example.agentlearning.model.AgentTask;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

/** Unit tests for legal and illegal task state transitions. */
@ExtendWith(MockitoExtension.class)
class AgentTaskServiceTest {

    @Mock
    private AgentTaskMapper mapper;

    @InjectMocks
    private AgentTaskService taskService;

    @Test
    void shouldMoveFailedTaskToRunningWhenRetryIsRequested() {
        AgentTask failed = new AgentTask("task-1", "demo", "description", "FAILED",
                "apply_demo_effect", "downstream failure", 3L, null, null);
        AgentTask pending = new AgentTask("task-1", "demo", "description", "RUNNING",
                "retry", null, 4L, null, null);
        when(mapper.findById("task-1")).thenReturn(failed, pending);
        when(mapper.transition("task-1", "FAILED", "RUNNING", "retry", null)).thenReturn(1);

        AgentTask result = taskService.transition("task-1", "retry", null, "tester");

        assertThat(result.status()).isEqualTo("RUNNING");
        verify(mapper).transition("task-1", "FAILED", "RUNNING", "retry", null);
    }

    @Test
    void shouldRejectIllegalTransitionFromSucceededTask() {
        AgentTask succeeded = new AgentTask("task-2", "done", "description", "SUCCEEDED",
                "complete", null, 2L, null, null);
        when(mapper.findById("task-2")).thenReturn(succeeded);

        assertThatThrownBy(() -> taskService.transition("task-2", "pause", null, "tester"))
                .isInstanceOf(IllegalStateException.class)
                .hasMessageContaining("不允许从 SUCCEEDED");
        verify(mapper, never()).transition(anyString(), anyString(), anyString(), anyString(), any());
    }
}
