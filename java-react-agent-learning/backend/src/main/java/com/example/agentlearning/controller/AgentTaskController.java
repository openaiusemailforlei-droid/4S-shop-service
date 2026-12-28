package com.example.agentlearning.controller;

import com.example.agentlearning.model.AgentTask;
import com.example.agentlearning.service.AgentTaskService;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/** API for creating, transitioning, and inspecting long-running Agent tasks. */
@RestController
@RequestMapping("/api/tasks")
@Validated
public class AgentTaskController {

    private final AgentTaskService taskService;

    public AgentTaskController(AgentTaskService taskService) {
        this.taskService = taskService;
    }

    @PostMapping
    public AgentTask create(@Valid @RequestBody CreateTaskRequest request) {
        return taskService.create(request.title(), request.description());
    }

    @GetMapping
    public List<AgentTask> findAll() {
        return taskService.findAll();
    }

    @PostMapping("/{id}/actions/{action}")
    public AgentTask act(@PathVariable String id, @PathVariable String action,
                         @RequestBody(required = false) TaskActionRequest request) {
        TaskActionRequest body = request == null ? new TaskActionRequest(null, null) : request;
        // The scheduled database worker observes RUNNING tasks and claims them with an atomic lease.
        return taskService.transition(id, action, body.comment(), body.actor());
    }

    public record CreateTaskRequest(@NotBlank String title, @NotBlank String description) { }
    public record TaskActionRequest(String comment, String actor) { }
}
