export interface AgentTask {
  id: string;
  title: string;
  description: string;
  status: string;
  currentStep: string;
  failureReason?: string;
  version: number;
  createdAt?: string;
  updatedAt?: string;
}

export interface AgentTaskCheckpoint {
  id: number;
  taskId: string;
  stepCode: string;
  stepOrder: number;
  status: 'STARTED' | 'COMPLETED' | 'FAILED';
  output?: string;
  updatedAt?: string;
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
