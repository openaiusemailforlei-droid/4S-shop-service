import axios from 'axios';

const http = axios.create({ baseURL: '/api', timeout: 60_000 });

export interface ChatTurnResult { conversationId: string; answer: string }
export interface AgentMessage { id: number; conversationId: string; role: string; content: string; createdAt: string }
export interface AgentTask { id: string; title: string; description: string; status: string; currentStep: string; failureReason?: string; version: number; createdAt: string; updatedAt: string }

export async function sendAgentMessage(message: string, conversationId?: string): Promise<ChatTurnResult> {
  const response = await http.post<ChatTurnResult>('/agent/chat', { message, conversationId });
  return response.data;
}
export async function getConversationMessages(id: string): Promise<AgentMessage[]> {
  const response = await http.get<AgentMessage[]>(`/agent/conversations/${id}/messages`);
  return response.data;
}
export async function getTasks(): Promise<AgentTask[]> {
  const response = await http.get<AgentTask[]>('/tasks');
  return response.data;
}
export async function createTask(title: string, description: string): Promise<AgentTask> {
  const response = await http.post<AgentTask>('/tasks', { title, description });
  return response.data;
}
export async function actOnTask(id: string, action: string, comment = ''): Promise<AgentTask> {
  const response = await http.post<AgentTask>(`/tasks/${id}/actions/${action}`, { comment, actor: 'learning-user' });
  return response.data;
}
