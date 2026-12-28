package com.example.agentlearning.service;

import com.example.agentlearning.agent.ModelCallExecutor;
import com.example.agentlearning.mapper.ConversationSummaryMapper;
import com.example.agentlearning.model.AgentMessage;
import com.example.agentlearning.model.ConversationSummary;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import java.time.OffsetDateTime;
import java.util.ArrayList;
import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

/** Verifies that summary cursor updates never skip messages omitted from a bounded prompt. */
@ExtendWith(MockitoExtension.class)
class ConversationSummaryServiceTest {

    @Mock
    private ConversationSummaryMapper summaryMapper;

    @Mock
    private ModelCallExecutor modelCallExecutor;

    @Mock
    private ConversationSummaryPersistenceService persistenceService;

    @InjectMocks
    private ConversationSummaryService summaryService;

    @Test
    void shouldNotAdvanceSummaryCursorPastMessagesExcludedByInputBudget() {
        List<AgentMessage> history = new ArrayList<>();
        String oversizedContent = "A".repeat(15_000) + "END-OF-MESSAGE";
        history.add(message(1L, oversizedContent));
        history.add(message(2L, "This later message must be summarized in a later batch."));
        for (long id = 3; id <= 26; id++) {
            history.add(message(id, "Recent message " + id));
        }
        when(summaryMapper.findByConversationId("conversation-1")).thenReturn(null);
        when(modelCallExecutor.isAvailable()).thenReturn(true);
        when(modelCallExecutor.generateSummary(anyString())).thenReturn("Durable summary");

        summaryService.refreshAndGet("conversation-1", history);

        verify(modelCallExecutor).generateSummary(argThat(prompt ->
                prompt.contains("A") && prompt.contains("END-OF-MESSAGE")
                        && !prompt.contains("This later message must be summarized")));
        verify(persistenceService).saveNextVersion("conversation-1", "Durable summary", 1L);
    }

    @Test
    void shouldRetainPreviousSummaryWhenNoModelIsConfigured() {
        List<AgentMessage> history = new ArrayList<>();
        for (long id = 1; id <= 26; id++) {
            history.add(message(id, "Message " + id));
        }
        when(summaryMapper.findByConversationId("conversation-1"))
                .thenReturn(new ConversationSummary(
                        "conversation-1", "Existing summary", 1L, 1L, OffsetDateTime.now()));
        when(modelCallExecutor.isAvailable()).thenReturn(false);

        String summary = summaryService.refreshAndGet("conversation-1", history);

        assertThat(summary).isEqualTo("Existing summary");
        verify(modelCallExecutor, never()).generateSummary(anyString());
        verify(persistenceService, never()).saveNextVersion(anyString(), anyString(), anyLong());
    }

    private AgentMessage message(Long id, String content) {
        return new AgentMessage(id, "conversation-1", "user", content, OffsetDateTime.now());
    }
}
