package com.example.agentlearning.agent;

import com.example.agentlearning.model.KnowledgeChunk;
import com.example.agentlearning.service.KnowledgeService;
import org.springframework.ai.tool.annotation.Tool;
import org.springframework.ai.tool.annotation.ToolParam;
import org.springframework.stereotype.Component;

import java.util.List;

/**
 * Explicitly allow-listed tools exposed to the model.
 * Tools return bounded information and never execute arbitrary SQL or application code.
 */
@Component
public class AgentTools {

    private final KnowledgeService knowledgeService;

    public AgentTools(KnowledgeService knowledgeService) {
        this.knowledgeService = knowledgeService;
    }

    @Tool(description = "Explain a supported enterprise AI Agent engineering topic.")
    public String explainEngineeringTopic(
            @ToolParam(description = "Topic such as Runtime, RAG, MCP, reliability, or memory") String topic) {
        if (topic == null || topic.isBlank()) {
            return "Please provide a topic.";
        }
        String normalized = topic.toLowerCase();
        if (normalized.contains("rag") || normalized.contains("retrieval")) {
            return "RAG retrieves relevant external knowledge and supplies grounded context to an LLM. A production pipeline usually includes parsing, chunking, metadata, embeddings, hybrid retrieval, reranking, and citation tracking.";
        }
        if (normalized.contains("mcp")) {
            return "MCP standardizes how an AI application discovers and invokes external tools and resources. The host still owns authentication, authorization, input validation, timeouts, and audit.";
        }
        if (normalized.contains("reliab") || normalized.contains("retry")) {
            return "Reliability requires bounded timeouts, classified retries with backoff, idempotency for side effects, circuit breakers, and an overall execution budget.";
        }
        if (normalized.contains("memory") || normalized.contains("context")) {
            return "Conversation memory separates recent working context from durable history and long-term user or domain knowledge. Retrieve only relevant records and summarize older turns to control token usage.";
        }
        return "An enterprise Agent Runtime coordinates model decisions, graph state, tool execution, policy checks, retries, budgets, persistence, and observability. It must keep the model separate from privileged application operations.";
    }

    @Tool(description = "Search the enterprise engineering knowledge base for relevant text passages.")
    public String searchEngineeringKnowledge(
            @ToolParam(description = "Keywords or a short phrase to search") String query) {
        List<KnowledgeChunk> matches = knowledgeService.search("engineering-notes", query);
        if (matches.isEmpty()) {
            return "No matching knowledge passages were found. Explain that the uploaded knowledge base has no matching content; do not invent citations.";
        }
        return matches.stream().limit(5)
                .map(chunk -> "[document=" + chunk.documentId() + ", chunk=" + chunk.chunkIndex() + "] " + chunk.content())
                .reduce((left, right) -> left + "\n\n" + right)
                .orElse("No matching knowledge passages were found.");
    }
}
