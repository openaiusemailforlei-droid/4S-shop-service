import { useState } from 'react';
import { Alert, Button, Card, Input, Space, Steps, Typography } from 'antd';
import { PlayCircleOutlined } from '@ant-design/icons';
import { executeGraphDemo } from '../api/agentApi';
import type { GraphDemoResult } from '../types/agent';

const { Title, Paragraph, Text } = Typography;

/** Interactive page for observing each node in a real LangGraph4j graph run. */
export function AgentLabPage() {
  const [message, setMessage] = useState('请解释 Agent Runtime 的职责');
  const [result, setResult] = useState<GraphDemoResult>();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string>();

  async function handleRun() {
    setLoading(true);
    setError(undefined);
    setResult(undefined);
    try {
      setResult(await executeGraphDemo(message));
    } catch {
      setError('图执行失败。请确认 Java 后端已启动，并查看后端日志。');
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="lesson-page">
      <div className="lesson-hero"><Title level={2}>Agent Runtime 实验室</Title><Paragraph>输入一段内容，观察 LangGraph4j 如何按 Node 顺序传递共享 State。当前演示聚焦图引擎，不会伪装成真实 LLM 对话。</Paragraph></div>
      <Card className="lesson-card">
        <Title level={4}>运行一次 Graph</Title>
        <Space.Compact style={{ width: '100%' }}>
          <Input value={message} onChange={(event) => setMessage(event.target.value)} onPressEnter={handleRun} placeholder="输入测试内容" />
          <Button type="primary" icon={<PlayCircleOutlined />} loading={loading} onClick={handleRun}>执行</Button>
        </Space.Compact>
      </Card>
      <Card className="lesson-card">
        <Title level={4}>Graph 执行轨迹</Title>
        {error && <Alert type="error" message={error} showIcon />}
        {result ? <>
          <Steps direction="vertical" current={result.executionTrace.length} items={result.executionTrace.map((step) => ({ title: step.split(':')[0], description: step.split(':').slice(1).join(':').trim(), status: 'finish' as const }))} />
          <div className="graph-result"><Text type="secondary">最终 State 中的 result</Text><Paragraph>{result.result}</Paragraph></div>
        </> : <Text type="secondary">执行后将在这里展示每个节点的状态更新。</Text>}
      </Card>
    </main>
  );
}
