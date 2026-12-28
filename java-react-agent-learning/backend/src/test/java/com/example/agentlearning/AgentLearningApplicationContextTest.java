package com.example.agentlearning;

import com.example.agentlearning.mapper.KnowledgeMapper;
import com.example.agentlearning.model.KnowledgeChunk;
import com.example.agentlearning.service.RetrievalEvaluationService;
import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.beans.factory.annotation.Autowired;

import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;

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

    @Autowired
    private KnowledgeMapper knowledgeMapper;

    @Autowired
    private RetrievalEvaluationService evaluationService;

    @Test
    void applicationContextStartsWithExternalServicesDisabled() {
        // Context startup validates Spring wiring, route mappings and MyBatis XML parsing.
    }

    @Test
    void seededGoldenDatasetProducesReproducibleRecallResults() {
        RetrievalEvaluationService.GoldenDatasetResult result =
                evaluationService.runGoldenDataset("engineering-notes", "v1");

        assertThat(result.totalCases()).isEqualTo(4);
        assertThat(result.passedCases()).isGreaterThanOrEqualTo(3);
        assertThat(result.averageRecall()).isGreaterThan(0.7);
    }

    @Test
    void starterKnowledgeCanBeRetrievedByMultipleQueryTerms() {
        List<KnowledgeChunk> matches = knowledgeMapper.searchChunks(
                "engineering-notes", "LangGraph4j Agent Runtime", 10);

        assertThat(matches).isNotEmpty();
        assertThat(matches.getFirst().content()).contains("LangGraph4j");
    }
}
