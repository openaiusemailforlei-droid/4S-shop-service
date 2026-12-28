package com.example.agentlearning.agent;

import org.springframework.ai.tool.annotation.Tool;
import org.springframework.ai.tool.annotation.ToolParam;
import org.springframework.stereotype.Component;

/**
 * Explicitly allow-listed tools exposed to the model.
 * Tools must return bounded, non-sensitive information and must not execute arbitrary SQL.
 */
@Component
public class AgentTools {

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
}
