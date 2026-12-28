import { useState } from 'react';
import { Alert, Button, Card, Input, List, Progress, Space, Tag, Typography } from 'antd';
import { ExperimentOutlined } from '@ant-design/icons';
import axios from 'axios';

const { Title, Paragraph, Text } = Typography;

interface EvaluationResult {
  query: string;
  retrievedPassageCount: number;
  expectedTerms: string[];
  matchedTerms: string[];
  expectedTermRecall: number;
  passages: string[];
}

interface GoldenDatasetResult {
  datasetVersion: string;
  totalCases: number;
  passedCases: number;
  averageRecall: number;
  cases: EvaluationResult[];
}

/** A simple, reproducible retrieval test page; score semantics are explicitly explained. */
export function EvaluationPage() {
  const [query, setQuery] = useState('LangGraph4j Agent Runtime');
  const [terms, setTerms] = useState('LangGraph4j,Agent Runtime,StateGraph');
  const [result, setResult] = useState<EvaluationResult>();
  const [goldenResult, setGoldenResult] = useState<GoldenDatasetResult>();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string>();

  async function runEvaluation() {
    const expectedTerms = terms.split(',').map(value => value.trim()).filter(Boolean);
    if (expectedTerms.length === 0 || !query.trim()) {
      setError('请填写检索问题和至少一个期望命中词。');
      return;
    }
    setLoading(true);
    setError(undefined);
    try {
      const response = await axios.post<EvaluationResult>('/api/evaluation/retrieval/engineering-notes', { query, expectedTerms });
      setResult(response.data);
    } catch {
      setError('评估失败，请先上传知识文档并确认后端可用。');
    } finally {
      setLoading(false);
    }
  }

  async function runGoldenDataset() {
    setLoading(true);
    setError(undefined);
    try {
      const response = await axios.get<GoldenDatasetResult>(
        '/api/evaluation/golden/engineering-notes/v1',
      );
      setGoldenResult(response.data);
    } catch {
      setError('Golden Dataset 执行失败，请确认数据库已初始化并且知识库可检索。');
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="lesson-page">
      <div className="lesson-hero"><Tag color="cyan">EVALUATION</Tag><Title level={2}>RAG 检索评估</Title><Paragraph>通过固定查询和期望关键词，观察检索结果是否覆盖预期信息。此处是可复现的基础 Recall 检查，不等同于完整语义质量评估。</Paragraph></div>
      <Card className="lesson-card">
        <Title level={4}>运行一个检索测试</Title>
        <Paragraph type="secondary">期望词用英文逗号分隔。系统已预置入门知识文档，也可以在知识库页面上传自己的资料。</Paragraph>
        <Space direction="vertical" style={{ width: '100%' }}>
          <Input value={query} onChange={event => setQuery(event.target.value)} placeholder="检索问题" />
          <Input value={terms} onChange={event => setTerms(event.target.value)} placeholder="期望命中词，逗号分隔" />
          <Space wrap><Button type="primary" icon={<ExperimentOutlined />} loading={loading} onClick={() => void runEvaluation()}>执行单条评估</Button><Button loading={loading} onClick={() => void runGoldenDataset()}>运行 Golden Dataset v1</Button></Space>
        </Space>
        {error && <Alert type="error" showIcon message={error} style={{ marginTop: 16 }} />}
      </Card>
      {result && <Card className="lesson-card">
        <Title level={4}>评估结果</Title>
        <Progress percent={Math.round(result.expectedTermRecall * 100)} status={result.expectedTermRecall >= 0.8 ? 'success' : 'normal'} />
        <Space wrap><Tag color="blue">检索片段：{result.retrievedPassageCount}</Tag><Tag color="success">命中：{result.matchedTerms.length}</Tag><Tag color="warning">未命中：{result.expectedTerms.length - result.matchedTerms.length}</Tag></Space>
        <Paragraph><Text strong>命中词：</Text>{result.matchedTerms.join('、') || '无'}</Paragraph>
        <Paragraph><Text strong>未命中词：</Text>{result.expectedTerms.filter(term => !result.matchedTerms.includes(term)).join('、') || '无'}</Paragraph>
        <List dataSource={result.passages} renderItem={(passage, index) => <List.Item><div><Text type="secondary">Passage {index + 1}</Text><Paragraph className="multiline-text">{passage}</Paragraph></div></List.Item>} />
      </Card>}
      {goldenResult && <Card className="lesson-card">
        <Title level={4}>Golden Dataset 回归结果 · {goldenResult.datasetVersion}</Title>
        <Space wrap>
          <Tag color="blue">用例数：{goldenResult.totalCases}</Tag>
          <Tag color="success">通过：{goldenResult.passedCases}</Tag>
          <Tag color="warning">未通过：{goldenResult.totalCases - goldenResult.passedCases}</Tag>
        </Space>
        <Progress percent={Math.round(goldenResult.averageRecall * 100)} />
        <Paragraph>平均 Expected Term Recall：{(goldenResult.averageRecall * 100).toFixed(1)}%。单条用例 Recall 不低于 80% 计为通过。</Paragraph>
        <List dataSource={goldenResult.cases} renderItem={(item) => (
          <List.Item>
            <div>
              <Text strong>{item.query}</Text>
              <Paragraph type="secondary">Recall：{(item.expectedTermRecall * 100).toFixed(1)}% · 命中 {item.matchedTerms.length}/{item.expectedTerms.length}</Paragraph>
              <Text type="secondary">命中词：{item.matchedTerms.join('、') || '无'}</Text>
            </div>
          </List.Item>
        )} />
      </Card>}
      <Card className="lesson-card"><Title level={4}>后续应加入的评估指标</Title><Paragraph className="multiline-text">Recall@K、Precision@K、MRR、nDCG、Reranker 增益、Faithfulness、Answer Relevance、Citation Precision、Tool Selection Accuracy、任务成功率和人工评审。Golden Dataset 应版本化，并在每次 Prompt、模型、Chunk 或索引变更后回归。</Paragraph></Card>
    </main>
  );
}
