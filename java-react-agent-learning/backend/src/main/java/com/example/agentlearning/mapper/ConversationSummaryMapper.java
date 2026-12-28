package com.example.agentlearning.mapper;

import com.example.agentlearning.model.ConversationSummary;
import org.apache.ibatis.annotations.Param;

/** MyBatis access to versioned long-term conversation summaries. */
public interface ConversationSummaryMapper {
    ConversationSummary findByConversationId(@Param("conversationId") String conversationId);
    void upsert(@Param("conversationId") String conversationId,
                @Param("summaryText") String summaryText,
                @Param("summarizedThroughMessageId") long summarizedThroughMessageId);
}
