package com.example.agentlearning.controller;

import com.example.agentlearning.model.AgentTaskCheckpoint;
import com.example.agentlearning.service.AgentTaskCheckpointService;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.PositiveOrZero;
import jakarta.validation.constraints.Size;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/** API for saving and inspecting durable task checkpoints. */
@RestController
@RequestMapping("/api/tasks/{taskId}/checkpoints")
public class AgentTaskCheckpointController {

    private final AgentTaskCheckpointService checkpointService;

    public AgentTaskCheckpointController(AgentTaskCheckpointService checkpointService) {
        this.checkpointService = checkpointService;
    }

    @PostMapping
    public AgentTaskCheckpoint save(@PathVariable String taskId,
                                    @Valid @RequestBody CheckpointRequest request) {
        return checkpointService.save(taskId, request.stepCode(), request.stepOrder(),
                request.status(), request.output());
    }

    @GetMapping
    public List<AgentTaskCheckpoint> list(@PathVariable String taskId) {
        return checkpointService.findByTaskId(taskId);
    }

    @GetMapping("/latest")
    public AgentTaskCheckpoint latest(@PathVariable String taskId) {
        return checkpointService.findLatest(taskId);
    }

    public record CheckpointRequest(
            @NotBlank @Size(max = 100) String stepCode,
            @NotNull @PositiveOrZero Integer stepOrder,
            @NotBlank String status,
            @Size(max = 20_000) String output) {
    }
}
