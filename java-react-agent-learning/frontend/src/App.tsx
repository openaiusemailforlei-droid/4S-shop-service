import { Layout, Menu, Typography } from 'antd';
import { BrowserRouter, Route, Routes, useLocation, useNavigate } from 'react-router-dom';
import { ApiOutlined, BookOutlined, DashboardOutlined, ExperimentOutlined, MessageOutlined, NodeIndexOutlined, SettingOutlined, UnorderedListOutlined } from '@ant-design/icons';
import { DashboardPage } from './pages/DashboardPage';
import { LessonPage } from './pages/LessonPage';
import { AgentLabPage } from './pages/AgentLabPage';
import { AgentChatPage } from './pages/AgentChatPage';
import { TaskManagementPage } from './pages/TaskManagementPage';
import { KnowledgeBasePage } from './pages/KnowledgeBasePage';
import { MonitoringPage } from './pages/MonitoringPage';
import { EvaluationPage } from './pages/EvaluationPage';
import { ToolManagementPage } from './pages/ToolManagementPage';

const { Header, Sider, Content } = Layout;

/** Application shell for the progressively implemented learning platform. */
function AppShell() {
  const location = useLocation();
  const navigate = useNavigate();
  const selectedKey = location.pathname.startsWith('/agent/chat') ? 'chat'
    : location.pathname.startsWith('/agent') ? 'agent'
    : location.pathname.startsWith('/tasks') ? 'tasks'
    : location.pathname.startsWith('/knowledge') ? 'knowledge'
    : location.pathname.startsWith('/monitoring') ? 'monitoring'
    : location.pathname.startsWith('/evaluation') ? 'evaluation'
    : location.pathname.startsWith('/tools') ? 'tools' : 'roadmap';
  return (
    <Layout className="app-layout">
      <Sider breakpoint="lg" collapsedWidth="0" className="app-sider">
        <div className="brand"><div className="brand-mark">A</div><span>Agent 工程学院</span></div>
        <Menu theme="dark" mode="inline" selectedKeys={[selectedKey]} onClick={({ key }) => {
          const destinations: Record<string, string> = { roadmap: '/', agent: '/agent', chat: '/agent/chat', tasks: '/tasks', knowledge: '/knowledge', monitoring: '/monitoring', evaluation: '/evaluation', tools: '/tools' };
          if (destinations[key]) navigate(destinations[key]);
        }} items={[
          { key: 'roadmap', icon: <DashboardOutlined />, label: '学习总览' },
          { key: 'chat', icon: <MessageOutlined />, label: 'Agent 对话' },
          { key: 'agent', icon: <NodeIndexOutlined />, label: 'LangGraph4j 实验室' },
          { key: 'tasks', icon: <UnorderedListOutlined />, label: '长任务与审批' },
          { key: 'knowledge', icon: <BookOutlined />, label: '知识库与 RAG' },
          { key: 'monitoring', icon: <SettingOutlined />, label: '运行监控' },
          { key: 'evaluation', icon: <ExperimentOutlined />, label: 'RAG 评估' },
          { key: 'tools', icon: <ApiOutlined />, label: 'Tools / MCP' },
          { key: 'settings', icon: <SettingOutlined />, label: '系统配置', disabled: true },
        ]} />
        <div className="sider-note">逐步构建 · 逐步理解<br />Learn by Building</div>
      </Sider>
      <Layout>
        <Header className="app-header"><Typography.Text>企业级 AI Agent 实战学习平台</Typography.Text><Typography.Text type="secondary">Java 21 / Spring Boot / LangGraph4j / React</Typography.Text></Header>
        <Content className="app-content"><Routes>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/lesson/:moduleCode" element={<LessonPage />} />
          <Route path="/agent" element={<AgentLabPage />} />
          <Route path="/agent/chat" element={<AgentChatPage />} />
          <Route path="/tasks" element={<TaskManagementPage />} />
          <Route path="/knowledge" element={<KnowledgeBasePage />} />
          <Route path="/monitoring" element={<MonitoringPage />} />
          <Route path="/evaluation" element={<EvaluationPage />} />
          <Route path="/tools" element={<ToolManagementPage />} />
        </Routes></Content>
      </Layout>
    </Layout>
  );
}

export default function App() {
  return <BrowserRouter><AppShell /></BrowserRouter>;
}
