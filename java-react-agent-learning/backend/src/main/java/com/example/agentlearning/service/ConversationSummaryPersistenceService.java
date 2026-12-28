package com.example.agentlearning.service;

import com.example.agentlearning.mapper.ConversationSummaryMapper;
import com.example.agentlearning.model.ConversationSummary;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/** Persists the current summary and its immutable history version atomically. */
@Service
public class ConversationSummaryPersistenceService {

    private final ConversationSummaryMapper summaryMapper;

    public ConversationSummaryPersistenceService(ConversationSummaryMapper summaryMapper) {
        this.summaryMapper = summaryMapper;
    }

    @Transactional
    public void saveNextVersion(String conversationId, String summaryText,
                                long summarizedThroughMessageId) {
        String lockedConversationId = summaryMapper.lockConversation(conversationId);
        if (lockedConversationId == null) {
            throw new IllegalArgumentException("会话不存在，无法保存摘要版本");
        }
        ConversationSummary previous = summaryMapper.findByConversationId(conversationId);
        if (previous != null && previous.summarizedThroughMessageId() != null
                && previous.summarizedThroughMessageId() >= summarizedThroughMessageId) {
            // A concurrent request already persisted an equal or newer summary cursor.
            return;
        }
        if (previous != null) {
            summaryMapper.insertHistory(previous.conversationId(), previous.version(),
                    previous.summaryText(), previous.summarizedThroughMessageId());
        }

        summaryMapper.upsert(conversationId, summaryText, summarizedThroughMessageId);
        ConversationSummary current = summaryMapper.findByConversationId(conversationId);
        if (current == null) {
            throw new IllegalStateException("Conversation summary was not persisted");
        }
        summaryMapper.insertHistory(current.conversationId(), current.version(),
                current.summaryText(), current.summarizedThroughMessageId());
    }
}
