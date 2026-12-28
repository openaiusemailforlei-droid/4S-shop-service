import axios from 'axios';
import type { AgentTask, AgentTaskCheckpoint } from '../types/task';

const http = axios.create({ baseURL: '/api', timeout: 10_000 });

export async function getTasks(): Promise<AgentTask[]> {
  return (await http.get<AgentTask[]>('/tasks')).data;
}

export async function createTask(title: string, description: string): Promise<AgentTask> {
  return (await http.post<AgentTask>('/tasks', { title, description })).data;
}

export async function taskAction(id: string, action: string, comment = ''): Promise<AgentTask> {
  return (await http.post<AgentTask>(`/tasks/${encodeURIComponent(id)}/actions/${action}`, { comment, actor: 'demo-user' })).data;
}

export async function getTaskCheckpoints(taskId: string): Promise<AgentTaskCheckpoint[]> {
  return (await http.get<AgentTaskCheckpoint[]>(`/tasks/${encodeURIComponent(taskId)}/checkpoints`)).data;
}

export async function getTaskSagaEffects(taskId: string) {
  return (await http.get<import('../types/task').AgentTaskEffect[]>(`/tasks/${encodeURIComponent(taskId)}/saga/effects`)).data;
}

export async function getTaskCompensations(taskId: string) {
  return (await http.get<import('../types/task').AgentTaskCompensation[]>(`/tasks/${encodeURIComponent(taskId)}/saga/compensations`)).data;
}

export async function compensateTaskEffect(taskId: string, effectId: number) {
  return (await http.post(`/tasks/${encodeURIComponent(taskId)}/saga/effects/${effectId}/compensate`)).data;
}
