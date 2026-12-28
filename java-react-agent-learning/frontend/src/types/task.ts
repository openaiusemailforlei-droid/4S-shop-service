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
