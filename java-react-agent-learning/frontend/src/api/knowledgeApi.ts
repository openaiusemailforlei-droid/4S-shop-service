import axios from 'axios';
import type { KnowledgeChunk, KnowledgeDocument } from '../types/knowledge';

const http = axios.create({ baseURL: '/api', timeout: 20_000 });

export async function getDocuments(baseId: string): Promise<KnowledgeDocument[]> {
  return (await http.get<KnowledgeDocument[]>(`/knowledge/${encodeURIComponent(baseId)}/documents`)).data;
}
export async function uploadDocument(baseId: string, file: File): Promise<KnowledgeDocument> {
  const form = new FormData();
  form.append('file', file);
  return (await http.post<KnowledgeDocument>(`/knowledge/${encodeURIComponent(baseId)}/documents`, form)).data;
}
export async function searchKnowledge(baseId: string, query: string): Promise<KnowledgeChunk[]> {
  return (await http.get<KnowledgeChunk[]>(`/knowledge/${encodeURIComponent(baseId)}/search`, { params: { q: query } })).data;
}
export async function deleteDocument(baseId: string, documentId: string): Promise<void> {
  await http.delete(`/knowledge/${encodeURIComponent(baseId)}/documents/${encodeURIComponent(documentId)}`);
}
