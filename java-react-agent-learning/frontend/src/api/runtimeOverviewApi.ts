import axios from 'axios';
import type { RuntimeOverview } from '../types/runtime';

export async function getRuntimeOverview(): Promise<RuntimeOverview> {
  return (await axios.get<RuntimeOverview>('/api/runtime/overview')).data;
}
