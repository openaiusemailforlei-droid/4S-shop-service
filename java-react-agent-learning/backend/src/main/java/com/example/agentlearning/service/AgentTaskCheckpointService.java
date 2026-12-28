package com.example.agentlearning.service;

import com.example.agentlearning.mapper.AgentTaskCheckpointMapper;
import com.example.agentlearning.mapper.AgentTaskMapper;
import com.example.agentlearning.model.AgentTask;
import com.example.agentlearning.model.AgentTaskCheckpoint;
import org.springframework.stereotype.Service;

import java.util.List;

/** Read-only checkpoint query service; only the trusted worker writes execution checkpoints. */
@Service
public class AgentTaskCheckpointService {

    private final AgentTaskCheckpointMapper checkpointMapper;
    private final AgentTaskMapper taskMapper;

    public AgentTaskCheckpointService(AgentTaskCheckpointMapper checkpointMapper,
                                      AgentTaskMapper taskMapper) {
        this.checkpointMapper = checkpointMapper;
        this.taskMapper = taskMapper;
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
