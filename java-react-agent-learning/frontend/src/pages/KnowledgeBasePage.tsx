import { useEffect, useState } from 'react';
import { Alert, Button, Card, Input, List, Popconfirm, Space, Tag, Typography, message } from 'antd';
import axios from 'axios';

const { Title, Paragraph, Text } = Typography;
interface KnowledgeDocument { id: string; knowledgeBaseId: string; fileName: string; contentType: string; status: string; chunkCount: number; errorMessage?: string; createdAt: string }
interface KnowledgeChunk { id: number; documentId: string; knowledgeBaseId: string; chunkIndex: number; content: string }

/** Knowledge ingestion screen. This version uses transparent keyword retrieval, not vector search. */
export function KnowledgeBasePage() {
  const [knowledgeBaseId, setKnowledgeBaseId] = useState('engineering-notes');
  const [documents, setDocuments] = useState<KnowledgeDocument[]>([]);
  const [query, setQuery] = useState('');
  const [chunks, setChunks] = useState<KnowledgeChunk[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  async function refresh() {
    try {
      const response = await axios.get<KnowledgeDocument[]>(`/api/knowledge/${encodeURIComponent(knowledgeBaseId)}/documents`);
      setDocuments(response.data);
      setError('');
    } catch { setError('知识库读取失败，请确认后端和 PostgreSQL 已启动。'); }
  }
  useEffect(() => { void refresh(); }, [knowledgeBaseId]);

  async function upload(file?: File) {
    if (!file) return;
    const body = new FormData();
    body.append('file', file);
    setLoading(true);
    try {
      await axios.post(`/api/knowledge/${encodeURIComponent(knowledgeBaseId)}/documents`, body);
      message.success('文档已切分并保存');
      await refresh();
    } catch (cause) {
      const detail = axios.isAxiosError(cause) ? cause.response?.data?.detail : undefined;
      message.error(typeof detail === 'string' ? detail : '上传失败。支持 TXT / MD；PDF / DOCX / PPTX 需要配置 LLAMA_CLOUD_API_KEY。');
    } finally { setLoading(false); }
  }

  async function search() {
    if (!query.trim()) return;
    try {
      const response = await axios.get<KnowledgeChunk[]>(`/api/knowledge/${encodeURIComponent(knowledgeBaseId)}/search`, { params: { q: query } });
      setChunks(response.data);
    } catch { message.error('检索失败，请检查输入和服务状态。'); }
  }

  async function remove(documentId: string) {
    try {
      await axios.delete(`/api/knowledge/${encodeURIComponent(knowledgeBaseId)}/documents/${encodeURIComponent(documentId)}`);
      message.success('文档已删除');
      setChunks([]);
      await refresh();
    } catch { message.error('删除失败'); }
  }

  return <main className="lesson-page">
    <div className="lesson-hero"><Tag color="cyan">KNOWLEDGE ENGINEERING</Tag><Title level={2}>知识库与 RAG</Title>
      <Paragraph>当前实现 TXT / Markdown 本地解析、PDF / DOCX / PPTX 的 LlamaParse API 解析、Chunk 切分和元数据持久化。配置 Milvus 与 Embedding 后，Agent 检索会切换为向量语义检索；未启用时明确回退到 PostgreSQL 关键词检索。</Paragraph></div>
    <Card className="lesson-card" title="知识库文档">
      <Space wrap style={{ marginBottom: 16 }}>
        <Text type="secondary">Knowledge Base ID</Text>
        <Input value={knowledgeBaseId} onChange={(event) => setKnowledgeBaseId(event.target.value)} maxLength={100} style={{ width: 220 }} />
        <Button loading={loading} onClick={() => document.getElementById('knowledge-upload')?.click()}>上传文档</Button>
        <input id="knowledge-upload" type="file" hidden accept=".txt,.md,.markdown,.pdf,.docx,.pptx" onChange={(event) => void upload(event.target.files?.[0])} />
      </Space>
      {error && <Alert type="warning" showIcon message={error} />}
      <List dataSource={documents} locale={{ emptyText: '当前知识库还没有文档' }} renderItem={(document) => <List.Item actions={[
        <Popconfirm title="确认删除这个文档及其所有 Chunk？" onConfirm={() => void remove(document.id)}><Button danger type="link">删除</Button></Popconfirm>
      ]}>
        <List.Item.Meta title={document.fileName} description={`Chunk：${document.chunkCount} · ${new Date(document.createdAt).toLocaleString()}`} />
        <Tag color={document.status === 'READY' ? 'success' : document.status === 'FAILED' ? 'error' : 'processing'}>{document.status}</Tag>
      </List.Item>} />
    </Card>
    <Card className="lesson-card" title="检索测试">
      <Space.Compact style={{ width: '100%' }}><Input value={query} onChange={(event) => setQuery(event.target.value)} onPressEnter={() => void search()} placeholder="输入要检索的关键词" /><Button type="primary" onClick={() => void search()}>检索</Button></Space.Compact>
      <List style={{ marginTop: 16 }} dataSource={chunks} locale={{ emptyText: '输入关键词进行检索' }} renderItem={(chunk) => <List.Item><div><Text type="secondary">文档 {chunk.documentId} · Chunk #{chunk.chunkIndex}</Text><Paragraph className="multiline-text">{chunk.content}</Paragraph></div></List.Item>} />
    </Card>
  </main>;
}
