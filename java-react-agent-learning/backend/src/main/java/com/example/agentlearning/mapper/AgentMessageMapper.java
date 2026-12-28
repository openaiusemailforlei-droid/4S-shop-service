package com.example.agentlearning.mapper;

import com.example.agentlearning.model.AgentMessage;
import org.apache.ibatis.annotations.Param;

import java.util.List;

/** MyBatis data access contract for conversations and message history. */
public interface AgentMessageMapper {
    void createConversation(@Param("id") String id, @Param("title") String title,
                            @Param("tenantId") String tenantId);
    void touchConversation(@Param("id") String id);
    void insertMessage(@Param("conversationId") String conversationId,
                       @Param("role") String role, @Param("content") String content);
    List<AgentMessage> findMessages(@Param("conversationId") String conversationId);
    boolean conversationExists(@Param("id") String id);
}
