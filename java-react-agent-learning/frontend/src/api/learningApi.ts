import axios from 'axios';
import type { LearningModule } from '../types/learning';

const http = axios.create({ baseURL: '/api', timeout: 10_000 });

export async function getLearningModules(): Promise<LearningModule[]> {
  const response = await http.get<LearningModule[]>('/learning/modules');
  return response.data;
}
