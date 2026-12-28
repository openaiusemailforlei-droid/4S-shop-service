export interface RuntimeOverview {
  status: string;
  modelAvailable: boolean;
  circuitState: string;
  activeModelCalls: number;
  queuedModelCalls: number;
  modelWorkerCapacity: number;
  mcpEnabled: boolean;
  vectorEnabled: boolean;
  llamaParseConfigured: boolean;
}
