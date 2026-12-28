package com.example.agentlearning.controller;

import com.example.agentlearning.mapper.AgentTaskMapper;
import com.example.agentlearning.model.AgentTask;
import com.example.agentlearning.model.AgentTaskCheckpoint;
import com.example.agentlearning.service.AgentTaskExecutionService;
import com.example.agentlearning.service.AgentTaskService;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/** API for creating, executing, pausing, resuming, approving, and inspecting long-running tasks. */
@RestController
@RequestMapping("/api/tasks")
@Validated
public class AgentTaskController {

    private final AgentTaskService taskService;
    private final AgentTaskExecutionService executionService;
    private final AgentTaskMapper taskMapper;

    public AgentTaskController(AgentTaskService taskService,
                               AgentTaskExecutionService executionService,
                               AgentTaskMapper taskMapper) {
        this.taskService = taskService;
        this.executionService = executionService;
        this.taskMapper = taskMapper;
    }

    @PostMapping
    public AgentTask create(@Valid @RequestBody CreateTaskRequest request) {
        return taskService.create(request.title(), request.description());
    }

    @GetMapping
    public List<AgentTask> findAll() {
        return taskService.findAll();
    }

    @GetMapping("/{id}/checkpoints")
    public List<AgentTaskCheckpoint> checkpoints(@PathVariable String id) {
        return taskMapper.findCheckpoints(id);
    }

    @PostMapping("/{id}/actions/{action}")
    public AgentTask act(@PathVariable String id, @PathVariable String action,
                         @RequestBody(required = false) TaskActionRequest request) {
        TaskActionRequest body = request == null ? new TaskActionRequest(null, null) : request;
        AgentTask task = taskService.transition(id, action, body.comment(), body.actor());
        if (List.of("start", "resume", "approve", "retry").contains(action)) {
            executionService.execute(id);
        }
        return task;
    }

    public record CreateTaskRequest(@NotBlank String title, @NotBlank String description) { }
    public record TaskActionRequest(String comment, String actor) { }
}
