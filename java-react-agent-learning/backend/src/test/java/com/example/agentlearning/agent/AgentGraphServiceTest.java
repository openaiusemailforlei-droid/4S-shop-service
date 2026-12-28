package com.example.agentlearning.agent;

import org.junit.jupiter.api.Test;

import static org.assertj.core.api.Assertions.assertThat;

class AgentGraphServiceTest {

    @Test
    void shouldExecuteAllNodesAndReturnTrace() {
        AgentGraphService service = new AgentGraphService();

        AgentGraphService.GraphDemoResult result = service.execute("Explain Agent Runtime");

        assertThat(result.result()).contains("Explain Agent Runtime");
        assertThat(result.executionTrace()).hasSize(3);
        assertThat(result.executionTrace().getFirst()).startsWith("validate_input");
        assertThat(result.executionTrace().getLast()).startsWith("finish");
    }
}
