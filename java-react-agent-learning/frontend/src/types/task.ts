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

export interface AgentTaskEffect {
  id: number;
  taskId: string;
  idempotencyKey: string;
  effectType: string;
  effectPayload: string;
  status: string;
  createdAt: string;
}
export interface AgentTaskCompensation {
  id: number;
  taskId: string;
  effectId: number;
  compensationAction: string;
  status: string;
  errorMessage?: string;
  createdAt: string;
  completedAt?: string;
}
