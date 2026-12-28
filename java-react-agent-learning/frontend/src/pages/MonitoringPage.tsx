import { useCallback, useEffect, useState } from 'react';
import { Alert, Button, Card, Col, Row, Skeleton, Statistic, Tag, Typography } from 'antd';
import { ReloadOutlined } from '@ant-design/icons';
import { getRuntimeOverview } from '../api/runtimeOverviewApi';
import type { RuntimeOverview } from '../types/runtime';

const { Title, Paragraph } = Typography;

/** Displays actual runtime configuration and bounded model executor capacity. */
export function MonitoringPage() {
  const [overview, setOverview] = useState<RuntimeOverview>();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string>();

  const refresh = useCallback(async () => {
    setLoading(true);
    try { setOverview(await getRuntimeOverview()); setError(undefined); }
    catch { setError('运行状态读取失败，请确认 Java 后端已经启动。'); }
    finally { setLoading(false); }
  }, []);

  useEffect(() => { void refresh(); }, [refresh]);

  if (loading && !overview) return <Skeleton active />;
  return (
    <main className="lesson-page">
      <div className="lesson-hero"><Tag color="cyan">OBSERVABILITY</Tag><Title level={2}>运行监控</Title><Paragraph>这里展示的是后端真实配置和执行器指标，不是模拟的监控数据。</Paragraph></div>
      <Card className="lesson-card">
        <div className="monitor-toolbar"><Title level={4}>Runtime 状态</Title><Button icon={<ReloadOutlined />} loading={loading} onClick={() => void refresh()}>刷新</Button></div>
        {error && <Alert type="error" showIcon message={error} />}
        {overview && <>
          <Row gutter={[16, 16]}>
            <Col xs={12} md={6}><Statistic title="服务状态" value={overview.status} /></Col>
            <Col xs={12} md={6}><Statistic title="模型可用" value={overview.modelAvailable ? '是' : '否'} /></Col>
            <Col xs={12} md={6}><Statistic title="执行中请求" value={overview.activeModelCalls} /></Col>
            <Col xs={12} md={6}><Statistic title="等待队列" value={overview.queuedModelCalls} /></Col>
          </Row>
          <Row gutter={[16, 16]} style={{ marginTop: 20 }}>
            <Col xs={12} md={6}><Statistic title="本实例输入 Tokens" value={overview.inputTokens} /></Col>
            <Col xs={12} md={6}><Statistic title="本实例输出 Tokens" value={overview.outputTokens} /></Col>
            <Col xs={12} md={6}><Statistic title="预估模型费用" value={overview.estimatedCostUsd} precision={6} prefix="$" /></Col>
            <Col xs={12} md={6}><Statistic title="费用单价" value={overview.costRatesConfigured ? '已配置' : '未配置'} /></Col>
          </Row>
          <div className="runtime-tags">
            <Tag color={overview.circuitState === 'CLOSED' ? 'success' : 'warning'}>Circuit Breaker: {overview.circuitState}</Tag>
            <Tag color={overview.mcpEnabled ? 'success' : 'default'}>MCP: {overview.mcpEnabled ? '已启用' : '未启用'}</Tag>
            <Tag color={overview.vectorEnabled ? 'success' : 'default'}>Milvus: {overview.vectorEnabled ? '已启用' : '未启用'}</Tag>
            <Tag color={overview.llamaParseConfigured ? 'success' : 'default'}>LlamaParse: {overview.llamaParseConfigured ? '已配置' : '未配置'}</Tag>
          </div>
          <Paragraph type="secondary">模型工作线程容量：{overview.modelWorkerCapacity}。Token 数来自模型供应商返回的 Usage，统计范围为当前 Java 实例启动以来；费用根据配置的每百万 Token 输入 / 输出单价估算，未配置单价时显示 0，不代表免费。实例重启后计数器会清零。</Paragraph>
        </>}
      </Card>
      <Card className="lesson-card"><Title level={4}>生产监控还需要哪些指标？</Title><Paragraph className="multiline-text">模型调用成功率与失败分类、P50/P95/P99 延迟、Token 输入输出量、单次请求成本、Tool 调用耗时、RAG Recall@K、用户反馈、队列积压、Checkpoint 恢复率、人工审批等待时长。这些指标应关联 traceId / conversationId / taskId，并避免记录密钥或敏感原文。</Paragraph></Card>
    </main>
  );
}
