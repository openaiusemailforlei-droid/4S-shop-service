package com.example.agentlearning.service;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.dao.DataAccessException;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.stereotype.Component;

import java.time.Duration;

/**
 * Optional Redis cache for the recent conversation window.
 * PostgreSQL remains the durable source of truth; Redis loss must never lose conversation history.
 */
@Component
public class ConversationContextCache {

    private static final Logger LOGGER = LoggerFactory.getLogger(ConversationContextCache.class);
    private static final Duration TTL = Duration.ofHours(12);

    private final StringRedisTemplate redisTemplate;
    private final boolean enabled;

    public ConversationContextCache(StringRedisTemplate redisTemplate,
                                    @Value("${agent.memory.redis-enabled:true}") boolean enabled) {
        this.redisTemplate = redisTemplate;
        this.enabled = enabled;
    }

    /** Returns null when caching is disabled, empty, or temporarily unavailable. */
    public String get(String conversationId) {
        if (!enabled) {
            return null;
        }
        try {
            return redisTemplate.opsForValue().get(key(conversationId));
        } catch (DataAccessException exception) {
            LOGGER.warn("Redis context read failed; falling back to PostgreSQL: {}", exception.getMessage());
            return null;
        }
    }

    /** Stores only the bounded recent context; the full transcript stays in PostgreSQL. */
    public void put(String conversationId, String context) {
        if (!enabled) {
            return;
        }
        try {
            redisTemplate.opsForValue().set(key(conversationId), context, TTL);
        } catch (DataAccessException exception) {
            LOGGER.warn("Redis context write failed; PostgreSQL history remains authoritative: {}", exception.getMessage());
        }
    }

    private String key(String conversationId) {
        return "agent:conversation:context:" + conversationId;
    }
}
