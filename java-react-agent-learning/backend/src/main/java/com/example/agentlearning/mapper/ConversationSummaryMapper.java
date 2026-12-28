package com.example.agentlearning.mapper;

import com.example.agentlearning.model.ConversationSummary;
import com.example.agentlearning.model.ConversationSummaryHistory;
import org.apache.ibatis.annotations.Param;

import java.util.List;

/** MyBatis access to versioned long-term conversation summaries. */
public interface ConversationSummaryMapper {
    String lockConversation(@Param("conversationId") String conversationId);
    ConversationSummary findByConversationId(@Param("conversationId") String conversationId);
    List<ConversationSummaryHistory> findHistoryByConversationId(@Param("conversationId") String conversationId);
    void insertHistory(@Param("conversationId") String conversationId,
                       @Param("version") Long version,
                       @Param("summaryText") String summaryText,
                       @Param("summarizedThroughMessageId") Long summarizedThroughMessageId);
    void upsert(@Param("conversationId") String conversationId,
                @Param("summaryText") String summaryText,
                @Param("summarizedThroughMessageId") long summarizedThroughMessageId);
}
