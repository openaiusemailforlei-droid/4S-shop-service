package com.example.agentlearning.service;

import com.example.agentlearning.mapper.AgentTaskMapper;
import com.example.agentlearning.model.AgentTask;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;

/**
 * Enforces explicit task state transitions.
 * The SQL update includes the expected old state to protect against concurrent updates.
 */
@Service
public class AgentTaskService {

    private static final Map<String, Set<String>> ALLOWED = Map.of(
            "PENDING", Set.of("RUNNING", "CANCELLED"),
            "RUNNING", Set.of("PAUSED", "WAITING_APPROVAL", "SUCCEEDED", "FAILED", "CANCELLED"),
            "PAUSED", Set.of("RUNNING", "CANCELLED"),
            "WAITING_APPROVAL", Set.of("RUNNING", "CANCELLED"),
            "FAILED", Set.of("PENDING"),
            "SUCCEEDED", Set.of(),
            "CANCELLED", Set.of()
    );

    private final AgentTaskMapper mapper;

    public AgentTaskService(AgentTaskMapper mapper) {
        this.mapper = mapper;
    }

    @Transactional
    public AgentTask create(String title, String description) {
        AgentTask task = new AgentTask(UUID.randomUUID().toString(), title, description,
                "PENDING", "created", null, 0L, null, null);
        mapper.insert(task);
        return mapper.findById(task.id());
    }

    public List<AgentTask> findAll() {
        return mapper.findAll();
    }

    @Transactional
    public AgentTask transition(String id, String action, String comment, String actor) {
        AgentTask task = requireTask(id);
        String target = switch (action) {
            case "start", "resume", "approve" -> "RUNNING";
            case "retry" -> "PENDING";
            case "pause" -> "PAUSED";
            case "request-approval" -> "WAITING_APPROVAL";
            case "complete" -> "SUCCEEDED";
            case "fail" -> "FAILED";
            case "cancel", "reject" -> "CANCELLED";
            default -> throw new IllegalArgumentException("不支持的任务操作: " + action);
        };
        if (!ALLOWED.getOrDefault(task.status(), Set.of()).contains(target)) {
            throw new IllegalStateException("不允许从 " + task.status() + " 转换到 " + target);
        }
        if (mapper.transition(id, task.status(), target, action, null) != 1) {
            throw new IllegalStateException("任务状态已被其他请求更新，请刷新后重试");
        }
        if ("approve".equals(action) || "reject".equals(action)) {
            mapper.insertApproval(id, "approve".equals(action) ? "APPROVED" : "REJECTED",
                    comment, actor == null || actor.isBlank() ? "demo-user" : actor);
        }
        return mapper.findById(id);
    }

    private AgentTask requireTask(String id) {
        AgentTask task = mapper.findById(id);
        if (task == null) {
            throw new IllegalArgumentException("任务不存在: " + id);
        }
        return task;
    }
}
