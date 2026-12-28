package com.example.agentlearning.service;

import com.example.agentlearning.mapper.AgentTaskCheckpointMapper;
import com.example.agentlearning.mapper.AgentTaskMapper;
import com.example.agentlearning.model.AgentTask;
import com.example.agentlearning.model.AgentTaskCheckpoint;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;

/** Persists step-level checkpoints so a worker can resume from the last completed step. */
@Service
public class AgentTaskCheckpointService {

    private final AgentTaskCheckpointMapper checkpointMapper;
    private final AgentTaskMapper taskMapper;

    public AgentTaskCheckpointService(AgentTaskCheckpointMapper checkpointMapper,
                                      AgentTaskMapper taskMapper) {
        this.checkpointMapper = checkpointMapper;
        this.taskMapper = taskMapper;
    }

    @Transactional
    public AgentTaskCheckpoint save(String taskId, String stepCode, int stepOrder,
                                    String status, String output) {
        AgentTask task = taskMapper.findById(taskId);
        if (task == null) {
            throw new IllegalArgumentException("任务不存在: " + taskId);
        }
        if (!List.of("RUNNING", "PAUSED").contains(task.status())) {
            throw new IllegalStateException("只有运行中或已暂停的任务可以保存 Checkpoint");
        }
        if (!List.of("STARTED", "COMPLETED", "FAILED").contains(status)) {
            throw new IllegalArgumentException("Checkpoint 状态必须是 STARTED、COMPLETED 或 FAILED");
        }
        if (stepCode == null || stepCode.isBlank() || stepCode.length() > 100) {
            throw new IllegalArgumentException("stepCode 不能为空且不能超过 100 个字符");
        }
        String safeOutput = output == null ? "" : output;
        if (safeOutput.length() > 20_000) {
            throw new IllegalArgumentException("Checkpoint 输出不能超过 20000 个字符");
        }
        checkpointMapper.upsert(taskId, stepCode, stepOrder, status, safeOutput);
        return checkpointMapper.findLatest(taskId);
    }

    public List<AgentTaskCheckpoint> findByTaskId(String taskId) {
        requireTask(taskId);
        return checkpointMapper.findByTaskId(taskId);
    }

    public AgentTaskCheckpoint findLatest(String taskId) {
        requireTask(taskId);
        return checkpointMapper.findLatest(taskId);
    }

    private void requireTask(String taskId) {
        AgentTask task = taskMapper.findById(taskId);
        if (task == null) {
            throw new IllegalArgumentException("任务不存在: " + taskId);
        }
    }
}
