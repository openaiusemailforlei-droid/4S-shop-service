import axios from 'axios';
import type { LearningLesson } from '../types/lesson';

const http = axios.create({ baseURL: '/api', timeout: 10_000 });

export async function getLesson(moduleCode: string): Promise<LearningLesson> {
  const response = await http.get<LearningLesson>(`/learning/lessons/${encodeURIComponent(moduleCode)}`);
  return response.data;
}
