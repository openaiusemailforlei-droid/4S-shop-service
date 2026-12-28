package com.example.agentlearning.controller;

import com.example.agentlearning.model.AgentTaskCompensation;
import com.example.agentlearning.model.AgentTaskEffect;
import com.example.agentlearning.service.AgentTaskSagaService;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Positive;
import jakarta.validation.constraints.Size;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/** API for an idempotent reservation side effect and its Saga compensation. */
@RestController
@RequestMapping("/api/tasks/{taskId}/saga")
public class AgentTaskSagaController {

    private final AgentTaskSagaService sagaService;

    public AgentTaskSagaController(AgentTaskSagaService sagaService) {
        this.sagaService = sagaService;
    }

    @PostMapping("/inventory-reservations")
    public AgentTaskEffect reserve(@PathVariable String taskId, @Valid @RequestBody ReservationRequest request) {
        return sagaService.reserveInventory(taskId, request.idempotencyKey(), request.sku(), request.quantity());
    }

    @PostMapping("/effects/{effectId}/compensate")
    public AgentTaskEffect compensate(@PathVariable String taskId, @PathVariable long effectId) {
        return sagaService.compensate(taskId, effectId);
    }

    @GetMapping("/effects")
    public List<AgentTaskEffect> effects(@PathVariable String taskId) {
        return sagaService.effects(taskId);
    }

    @GetMapping("/compensations")
    public List<AgentTaskCompensation> compensations(@PathVariable String taskId) {
        return sagaService.compensations(taskId);
    }

    public record ReservationRequest(
            @NotBlank @Size(min = 8, max = 160) String idempotencyKey,
            @NotBlank @Size(max = 100) String sku,
            @Positive int quantity) {
    }
}
