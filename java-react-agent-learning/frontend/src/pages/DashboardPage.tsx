import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Alert, Card, Col, Empty, Progress, Row, Skeleton, Tag, Typography } from 'antd';
import { BookOutlined, ClockCircleOutlined, RocketOutlined } from '@ant-design/icons';
import { getLearningModules } from '../api/learningApi';
import type { LearningModule } from '../types/learning';

const { Title, Paragraph, Text } = Typography;

/** Main page: shows the learning roadmap loaded from the Java/MyBatis API. */
export function DashboardPage() {
  const navigate = useNavigate();
  const [modules, setModules] = useState<LearningModule[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string>();

  useEffect(() => {
    let active = true;
    getLearningModules()
      .then((data) => { if (active) setModules(data); })
      .catch(() => { if (active) setError('无法连接后端服务。请确认 Spring Boot 和 PostgreSQL 已启动。'); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, []);

  return (
    <main className="dashboard-page">
      <section className="hero-panel">
        <div>
          <Tag color="cyan">JAVA · REACT · ENTERPRISE AI</Tag>
          <Title level={1}>从能运行的 Agent，走向能上线的 Agent</Title>
          <Paragraph>用一个真实的企业级 AI Agent 应用，逐步学习运行时、可靠性、上下文工程、RAG、工作流、安全与可观测性。</Paragraph>
        </div>
        <div className="hero-icon"><RocketOutlined /></div>
      </section>
      <Row gutter={[16, 16]} className="summary-row">
        <Col xs={24} md={8}><Card className="metric-card"><BookOutlined /><Text type="secondary">学习模块</Text><Title level={2}>{modules.length || '—'}</Title></Card></Col>
        <Col xs={24} md={8}><Card className="metric-card"><ClockCircleOutlined /><Text type="secondary">建议学习方式</Text><Title level={2}>每天 2 小时</Title></Card></Col>
        <Col xs={24} md={8}><Card className="metric-card"><RocketOutlined /><Text type="secondary">最终目标</Text><Title level={2}>生产级 Agent</Title></Card></Col>
      </Row>
      <div className="section-heading">
        <div><Title level={3}>学习路线</Title><Text type="secondary">每个模块都会结合系统页面、代码实现、运行轨迹和面试表达。</Text></div>
        <Progress percent={0} showInfo={false} strokeColor="#12b8a6" />
      </div>
      {error && <Alert type="error" showIcon message={error} />}
      {loading ? <Skeleton active paragraph={{ rows: 5 }} /> : modules.length === 0 ? <Empty description="暂无学习模块" /> : (
        <Row gutter={[16, 16]}>
          {modules.map((module, index) => (
            <Col xs={24} md={12} xl={8} key={module.code}>
              <Card className="module-card" hoverable onClick={() => navigate(`/lesson/${module.code}`)}>
                <div className="module-topline"><Tag>{String(index + 1).padStart(2, '0')}</Tag><Text type="secondary">{module.category}</Text></div>
                <Title level={4}>{module.title}</Title>
                <Paragraph type="secondary">{module.summary}</Paragraph>
                <div className="module-footer"><Tag color="blue">{module.difficulty}</Tag><Text type="secondary">约 {module.estimatedMinutes} 分钟</Text></div>
              </Card>
            </Col>
          ))}
        </Row>
      )}
    </main>
  );
}
