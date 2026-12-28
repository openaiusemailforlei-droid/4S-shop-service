package com.example.agentlearning;

import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.SpringBootTest;

/** Starts the complete application against PostgreSQL to validate mapper XML and bean wiring. */
@SpringBootTest(properties = {
        "spring.datasource.url=jdbc:postgresql://localhost:5432/agent_learning",
        "spring.datasource.username=agent",
        "spring.datasource.password=agent",
        "spring.ai.model.chat=none",
        "spring.ai.model.embedding=none",
        "spring.ai.model.audio.speech=none",
        "spring.ai.model.audio.transcription=none",
        "spring.ai.model.image=none",
        "spring.ai.model.moderation=none",
        "spring.ai.mcp.client.enabled=false",
        "agent.rag.vector-enabled=false"
})
class AgentLearningApplicationContextTest {

    @Test
    void applicationContextStartsWithExternalServicesDisabled() {
        // Context startup validates Spring wiring, route mappings and MyBatis XML parsing.
    }
}
