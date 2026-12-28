export interface RuntimeOverview {
  status: string;
  modelAvailable: boolean;
  circuitState: string;
  activeModelCalls: number;
  queuedModelCalls: number;
  modelWorkerCapacity: number;
  inputTokens: number;
  outputTokens: number;
  estimatedCostUsd: number;
  costRatesConfigured: boolean;
  mcpEnabled: boolean;
  vectorEnabled: boolean;
  llamaParseConfigured: boolean;
}
