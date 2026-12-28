import axios from 'axios';
import type { GraphDemoResult } from '../types/agent';

const http = axios.create({ baseURL: '/api', timeout: 20_000 });

export async function executeGraphDemo(message: string): Promise<GraphDemoResult> {
  const response = await http.post<GraphDemoResult>('/agent/graph-demo', { message });
  return response.data;
}
