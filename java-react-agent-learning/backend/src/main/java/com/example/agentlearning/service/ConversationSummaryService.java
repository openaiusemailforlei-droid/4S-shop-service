package com.example.agentlearning.service;

import com.example.agentlearning.agent.ModelCallExecutor;
import com.example.agentlearning.mapper.ConversationSummaryMapper;
import com.example.agentlearning.model.AgentMessage;
import com.example.agentlearning.model.ConversationSummary;
import com.example.agentlearning.model.ConversationSummaryHistory;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;

import java.util.ArrayList;
import java.util.List;

/**
 * Maintains a durable summary for older conversation turns.
 * Recent messages stay verbatim; summarized message IDs prevent re-summarizing the same history.
 */
@Service
public class ConversationSummaryService {

    private static final Logger LOGGER = LoggerFactory.getLogger(ConversationSummaryService.class);
    private static final int RECENT_MESSAGE_COUNT = 24;
    private static final int MAX_SUMMARY_INPUT_CHARACTERS = 12_000;
    private static final int MAX_PREVIOUS_SUMMARY_CHARACTERS = 4_000;

    private final ConversationSummaryMapper summaryMapper;
    private final ModelCallExecutor modelCallExecutor;
    private final ConversationSummaryPersistenceService persistenceService;

    public ConversationSummaryService(ConversationSummaryMapper summaryMapper,
                                      ModelCallExecutor modelCallExecutor,
                                      ConversationSummaryPersistenceService persistenceService) {
        this.summaryMapper = summaryMapper;
        this.modelCallExecutor = modelCallExecutor;
        this.persistenceService = persistenceService;
    }

    /**
     * Updates the summary only for newly eligible older messages.
     * If the summarization provider fails, the last valid summary is retained.
     */
    public String refreshAndGet(String conversationId, List<AgentMessage> history) {
        ConversationSummary existing = summaryMapper.findByConversationId(conversationId);
        String previousSummary = existing == null ? "" : existing.summaryText();
        int cutoff = Math.max(0, history.size() - RECENT_MESSAGE_COUNT);
        if (cutoff == 0 || !modelCallExecutor.isAvailable()) {
            return previousSummary;
        }

        long summarizedThrough = existing == null || existing.summarizedThroughMessageId() == null
                ? 0L : existing.summarizedThroughMessageId();
        List<AgentMessage> newlyEligible = history.subList(0, cutoff).stream()
                .filter(message -> message.id() != null && message.id() > summarizedThrough)
                .toList();
        if (newlyEligible.isEmpty()) {
            return previousSummary;
        }

        // Process the oldest eligible messages first. Never advance the summary cursor
        // past messages that were omitted because the model input budget was exhausted.
        List<AgentMessage> batch = new ArrayList<>();
        List<String> promptLines = new ArrayList<>();
        int usedCharacters = 0;
        for (AgentMessage message : newlyEligible) {
            String line = message.role() + ": " + message.content();
            int remaining = MAX_SUMMARY_INPUT_CHARACTERS - usedCharacters;
            int lineCost = line.length() + (batch.isEmpty() ? 0 : 1);
            if (lineCost > remaining) {
                if (batch.isEmpty() && remaining > 0) {
                    promptLines.add(truncateMiddle(line, remaining));
                    batch.add(message);
                }
                break;
            }
            promptLines.add(line);
            batch.add(message);
            usedCharacters += lineCost;
        }
        if (batch.isEmpty()) {
            return previousSummary;
        }

        String boundedPreviousSummary = truncateMiddle(previousSummary, MAX_PREVIOUS_SUMMARY_CHARACTERS);
        String prompt = "Previous durable summary:\n" + boundedPreviousSummary
                + "\n\nOldest unsummarized messages (in chronological order):\n"
                + String.join("\n", promptLines);
        try {
            String updatedSummary = modelCallExecutor.generateSummary(prompt);
            if (updatedSummary == null || updatedSummary.isBlank()) {
                return previousSummary;
            }
            long lastIncludedId = batch.getLast().id();
            persistenceService.saveNextVersion(conversationId, updatedSummary, lastIncludedId);
            return updatedSummary;
        } catch (RuntimeException exception) {
            LOGGER.warn("Conversation summarization failed; retaining previous summary: {}", exception.getMessage());
            return previousSummary;
        }
    }

    /** Returns immutable summary versions from newest to oldest. */
    public List<ConversationSummaryHistory> history(String conversationId) {
        return summaryMapper.findHistoryByConversationId(conversationId);
    }

    /** Keeps both the beginning and end of one unusually large message. */
    private String truncateMiddle(String value, int maxCharacters) {
        if (value.length() <= maxCharacters) {
            return value;
        }
        String marker = " ...[middle omitted]... ";
        int contentLength = Math.max(0, maxCharacters - marker.length());
        int prefixLength = contentLength / 2;
        int suffixLength = contentLength - prefixLength;
        return value.substring(0, prefixLength) + marker
                + value.substring(value.length() - suffixLength);
    }


}
