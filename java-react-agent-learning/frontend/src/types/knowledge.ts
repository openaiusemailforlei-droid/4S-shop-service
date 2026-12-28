export interface KnowledgeDocument {
  id: string;
  knowledgeBaseId: string;
  fileName: string;
  contentType: string;
  status: string;
  chunkCount: number;
  errorMessage?: string;
  createdAt?: string;
}
export interface KnowledgeChunk {
  id: number;
  documentId: string;
  knowledgeBaseId: string;
  chunkIndex: number;
  content: string;
}
