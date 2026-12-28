import { Layout, Menu, Typography } from 'antd';
import { BrowserRouter, Route, Routes, useLocation, useNavigate } from 'react-router-dom';
import { BookOutlined, DashboardOutlined, MessageOutlined, NodeIndexOutlined, SettingOutlined } from '@ant-design/icons';
import { DashboardPage } from './pages/DashboardPage';
import { LessonPage } from './pages/LessonPage';
import { AgentLabPage } from './pages/AgentLabPage';

const { Header, Sider, Content } = Layout;

/** Application shell. Additional pages will be introduced alongside each backend stage. */
function AppShell() {
  const location = useLocation();
  const navigate = useNavigate();
  const selectedKey = location.pathname.startsWith('/agent') ? 'agent' : 'roadmap';
  return (
    <Layout className="app-layout">
      <Sider breakpoint="lg" collapsedWidth="0" className="app-sider">
        <div className="brand"><div className="brand-mark">A</div><span>Agent 工程学院</span></div>
        <Menu theme="dark" mode="inline" selectedKeys={[selectedKey]} onClick={({ key }) => navigate(key === 'agent' ? '/agent' : '/')} items={[
          { key: 'roadmap', icon: <DashboardOutlined />, label: '学习总览' },
          { key: 'agent', icon: <MessageOutlined />, label: 'Agent Runtime 实验室' },
          { key: 'workflow', icon: <NodeIndexOutlined />, label: 'Workflow 可视化', disabled: true },
          { key: 'knowledge', icon: <BookOutlined />, label: '知识库与 RAG', disabled: true },
          { key: 'settings', icon: <SettingOutlined />, label: '系统配置', disabled: true },
        ]} />
        <div className="sider-note">逐步构建 · 逐步理解<br />Learn by Building</div>
      </Sider>
      <Layout>
        <Header className="app-header"><Typography.Text>企业级 AI Agent 实战学习平台</Typography.Text><Typography.Text type="secondary">Java 21 / Spring Boot / React</Typography.Text></Header>
        <Content className="app-content"><Routes><Route path="/" element={<DashboardPage />} /><Route path="/lesson/:moduleCode" element={<LessonPage />} /><Route path="/agent" element={<AgentLabPage />} /></Routes></Content>
      </Layout>
    </Layout>
  );
}

export default function App() {
  return <BrowserRouter><AppShell /></BrowserRouter>;
}
