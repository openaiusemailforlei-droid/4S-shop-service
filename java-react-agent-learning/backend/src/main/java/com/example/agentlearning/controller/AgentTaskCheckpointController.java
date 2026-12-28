package com.example.agentlearning.controller;

import com.example.agentlearning.model.AgentTaskCheckpoint;
import com.example.agentlearning.service.AgentTaskCheckpointService;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/** Read-only API for inspecting worker-owned durable task checkpoints. */
@RestController
@RequestMapping("/api/tasks/{taskId}/checkpoints")
public class AgentTaskCheckpointController {

    private final AgentTaskCheckpointService checkpointService;

    public AgentTaskCheckpointController(AgentTaskCheckpointService checkpointService) {
        this.checkpointService = checkpointService;
    }

    @GetMapping
    public List<AgentTaskCheckpoint> list(@PathVariable String taskId) {
        return checkpointService.findByTaskId(taskId);
    }

    @GetMapping("/latest")
    public AgentTaskCheckpoint latest(@PathVariable String taskId) {
        return checkpointService.findLatest(taskId);
    }
}
