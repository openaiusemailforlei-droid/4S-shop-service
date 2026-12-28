import axios from 'axios';

export interface ToolDescriptor {
  name: string;
  description: string;
  permissionLevel: string;
  source: string;
}
export interface ToolCatalog {
  localTools: ToolDescriptor[];
  mcpEnabled: boolean;
  mcpServerUrl: string;
  allowedMcpTools: string[];
  note: string;
}

export async function getToolCatalog(): Promise<ToolCatalog> {
  return (await axios.get<ToolCatalog>('/api/runtime/tools')).data;
}
