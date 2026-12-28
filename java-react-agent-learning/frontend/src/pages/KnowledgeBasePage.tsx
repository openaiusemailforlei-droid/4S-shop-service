import { useCallback, useEffect, useState } from 'react';
import { Alert, Button, Card, Input, List, Popconfirm, Space, Table, Tag, Typography, Upload, message } from 'antd';
import type { UploadFile } from 'antd';
import { DeleteOutlined, FileAddOutlined, SearchOutlined } from '@ant-design/icons';
import { deleteDocument, getDocuments, searchKnowledge, uploadDocument } from '../api/knowledgeApi';
import type { KnowledgeChunk, KnowledgeDocument } from '../types/knowledge';

const { Title, Paragraph, Text } = Typography;

/** Text-first knowledge base page with real upload, chunking, keyword search, and deletion APIs. */
export function KnowledgeBasePage() {
  const [documents, setDocuments] = useState<KnowledgeDocument[]>([]);
  const [chunks, setChunks] = useState<KnowledgeChunk[]>([]);
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string>();
  const [baseId] = useState('engineering-notes');

  const refresh = useCallback(async () => {
    setLoading(true);
    try { setDocuments(await getDocuments(baseId)); setError(undefined); }
    catch { setError('知识库加载失败，请确认后端和数据库已启动。'); }
    finally { setLoading(false); }
  }, [baseId]);

  useEffect(() => { void refresh(); }, [refresh]);

  async function handleUpload(file: File) {
    try {
      await uploadDocument(baseId, file);
      message.success('文档已切分并保存');
      await refresh();
    } catch {
      message.error('上传失败。当前版本仅支持 TXT 和 Markdown，单文件最大 2 MB。');
    }
    return Upload.LIST_IGNORE;
  }

  async function handleSearch() {
    try { setChunks(await searchKnowledge(baseId, query)); setError(undefined); }
    catch { setError('检索失败，请输入关键词并检查服务状态。'); }
  }

  async function handleDelete(document: KnowledgeDocument) {
    try { await deleteDocument(baseId, document.id); message.success('文档已删除'); await refresh(); }
    catch { setError('删除失败，请刷新后重试。'); }
  }

  return (
    <main className="lesson-page">
      <div className="lesson-hero"><Tag color="cyan">KNOWLEDGE ENGINEERING</Tag><Title level={2}>知识库与 RAG 实验室</Title><Paragraph>当前阶段实现真实的文本上传、重叠分块、PostgreSQL 持久化和关键词检索。Embedding、Milvus 向量检索、Rerank 与 LlamaParse 文档解析会在下一层接入。</Paragraph></div>
      <Card className="lesson-card">
        <Space style={{ width: '100%', justifyContent: 'space-between' }}><Title level={4}>知识文档</Title><Upload accept=".txt,.md,.markdown" showUploadList={false} beforeUpload={(file: UploadFile) => handleUpload(file as unknown as File)}><Button type="primary" icon={<FileAddOutlined />}>上传 TXT / MD</Button></Upload></Space>
        <Text type="secondary">知识库 ID：{baseId} · 最大 2 MB · 当前版本仅支持纯文本与 Markdown</Text>
        {error && <Alert style={{ marginTop: 12 }} type="error" showIcon message={error} />}
        <Table rowKey="id" loading={loading} dataSource={documents} pagination={{ pageSize: 6 }} columns={[
          { title: '文件名', dataIndex: 'fileName', key: 'fileName' },
          { title: '状态', dataIndex: 'status', key: 'status', render: (status: string) => <Tag color={status === 'READY' ? 'success' : 'processing'}>{status}</Tag> },
          { title: 'Chunk 数', dataIndex: 'chunkCount', key: 'chunkCount' },
          { title: '操作', key: 'actions', render: (_: unknown, document: KnowledgeDocument) => <Popconfirm title="确定删除这份文档及其分块？" onConfirm={() => void handleDelete(document)}><Button danger size="small" icon={<DeleteOutlined />}>删除</Button></Popconfirm> },
        ]} />
      </Card>
      <Card className="lesson-card">
        <Title level={4}>知识检索测试</Title>
        <Space.Compact style={{ width: '100%' }}><Input value={query} onChange={(event) => setQuery(event.target.value)} onPressEnter={() => void handleSearch()} placeholder="输入关键词，例如 LangGraph4j" /><Button type="primary" icon={<SearchOutlined />} onClick={() => void handleSearch()}>检索</Button></Space.Compact>
        <List dataSource={chunks} locale={{ emptyText: '检索结果会显示在这里' }} renderItem={(chunk) => <List.Item><div><Text type="secondary">文档 {chunk.documentId} · Chunk {chunk.chunkIndex}</Text><Paragraph className="multiline-text">{chunk.content}</Paragraph></div></List.Item>} />
      </Card>
      <Card className="lesson-card"><Title level={4}>从关键词检索到生产级 RAG</Title><Paragraph className="multiline-text">当前：文本解析 → Chunk（900 字符，重叠 120 字符）→ PostgreSQL 保存 → ILIKE 关键词检索。\n目标：LlamaParse 解析 PDF / Office → Java 规范化 Metadata → Embedding → Milvus 向量检索 + PostgreSQL 全文检索 → RRF 混合排序 → Reranker → 将带来源的片段交给 Agent，并记录引用。</Paragraph></Card>
    </main>
  );
}
