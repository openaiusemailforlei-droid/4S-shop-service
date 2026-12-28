package com.example.agentlearning.service;

import com.example.agentlearning.mapper.ConversationSummaryMapper;
import com.example.agentlearning.model.ConversationSummary;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.InOrder;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import java.time.OffsetDateTime;

import static org.mockito.Mockito.*;

/** Verifies summary version snapshots are saved after the current row is advanced. */
@ExtendWith(MockitoExtension.class)
class ConversationSummaryPersistenceServiceTest {

    @Mock
    private ConversationSummaryMapper summaryMapper;

    @InjectMocks
    private ConversationSummaryPersistenceService persistenceService;

    @Test
    void shouldIgnoreStaleSummaryCursorFromConcurrentRequest() {
        ConversationSummary newer = new ConversationSummary(
                "conversation-1", "Newer summary", 80L, 5L, OffsetDateTime.now());
        when(summaryMapper.lockConversation("conversation-1")).thenReturn("conversation-1");
        when(summaryMapper.findByConversationId("conversation-1")).thenReturn(newer);

        persistenceService.saveNextVersion("conversation-1", "Stale summary", 42L);

        verify(summaryMapper).lockConversation("conversation-1");
        verify(summaryMapper, never()).upsert(anyString(), anyString(), anyLong());
        verify(summaryMapper, never()).insertHistory(anyString(), anyLong(), anyString(), anyLong());
    }

    @Test
    void shouldPersistCurrentSummaryAndItsVersionSnapshotInOrder() {
        ConversationSummary previous = new ConversationSummary(
                "conversation-1", "Previous summary", 24L, 2L, OffsetDateTime.now());
        ConversationSummary current = new ConversationSummary(
                "conversation-1", "Updated summary", 42L, 3L, OffsetDateTime.now());
        when(summaryMapper.lockConversation("conversation-1")).thenReturn("conversation-1");
        when(summaryMapper.findByConversationId("conversation-1"))
                .thenReturn(previous, current);

        persistenceService.saveNextVersion("conversation-1", "Updated summary", 42L);

        InOrder order = inOrder(summaryMapper);
        order.verify(summaryMapper).lockConversation("conversation-1");
        order.verify(summaryMapper).findByConversationId("conversation-1");
        order.verify(summaryMapper).insertHistory(
                "conversation-1", 2L, "Previous summary", 24L);
        order.verify(summaryMapper).upsert("conversation-1", "Updated summary", 42L);
        order.verify(summaryMapper).findByConversationId("conversation-1");
        order.verify(summaryMapper).insertHistory(
                "conversation-1", 3L, "Updated summary", 42L);
    }
}
