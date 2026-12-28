import axios from 'axios';
import type { AgentTask } from '../types/task';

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

export interface AgentTaskCheckpoint {
  id: number;
  taskId: string;
  stepCode: string;
  stepOrder: number;
  status: string;
  output?: string;
  updatedAt?: string;
}

export async function getTaskCheckpoints(taskId: string): Promise<AgentTaskCheckpoint[]> {
  return (await http.get<AgentTaskCheckpoint[]>(`/tasks/${encodeURIComponent(taskId)}/checkpoints`)).data;
}

export async function saveTaskCheckpoint(taskId: string, payload: {
  stepCode: string; stepOrder: number; status: string; output: string;
}): Promise<AgentTaskCheckpoint> {
  return (await http.post<AgentTaskCheckpoint>(`/tasks/${encodeURIComponent(taskId)}/checkpoints`, payload)).data;
}
