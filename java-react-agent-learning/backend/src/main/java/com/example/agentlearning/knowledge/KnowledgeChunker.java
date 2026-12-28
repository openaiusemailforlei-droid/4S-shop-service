package com.example.agentlearning.knowledge;

import org.springframework.stereotype.Component;

import java.util.ArrayList;
import java.util.List;

/** Splits normalized text into bounded overlapping chunks for retrieval. */
@Component
public class KnowledgeChunker {

    private static final int CHUNK_SIZE = 900;
    private static final int CHUNK_OVERLAP = 120;

    public List<String> split(String content) {
        List<String> chunks = new ArrayList<>();
        int start = 0;
        while (start < content.length()) {
            int end = Math.min(start + CHUNK_SIZE, content.length());
            if (end < content.length()) {
                int boundary = content.lastIndexOf("\n", end);
                if (boundary > start + CHUNK_SIZE / 2) {
                    end = boundary;
                }
            }
            String chunk = content.substring(start, end).trim();
            if (!chunk.isBlank()) {
                chunks.add(chunk);
            }
            if (end == content.length()) {
                break;
            }
            start = Math.max(start + 1, end - CHUNK_OVERLAP);
        }
        return List.copyOf(chunks);
    }
}
