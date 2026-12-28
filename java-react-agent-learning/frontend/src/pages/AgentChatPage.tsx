import { useState } from 'react';
import { Alert, Button, Card, Input, List, Space, Spin, Tag, Typography } from 'antd';
import { SendOutlined, UserOutlined, RobotOutlined } from '@ant-design/icons';
import axios from 'axios';

const { Title, Paragraph, Text } = Typography;

interface ChatMessage { role: 'user' | 'assistant'; content: string; }
interface ChatResponse { conversationId: string; answer: string; }

/** Chat page connected to the Java chat API and PostgreSQL-backed conversation history. */
export function AgentChatPage() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [conversationId, setConversationId] = useState<string>();
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string>();

  async function sendMessage() {
    const message = input.trim();
    if (!message || loading) return;
    setMessages((current) => [...current, { role: 'user', content: message }]);
    setInput('');
    setLoading(true);
    setError(undefined);
    try {
      const response = await axios.post<ChatResponse>('/api/agent/chat', { conversationId, message });
      setConversationId(response.data.conversationId);
      setMessages((current) => [...current, { role: 'assistant', content: response.data.answer }]);
    } catch (requestError) {
      const detail = axios.isAxiosError(requestError)
        ? (requestError.response?.data?.detail as string | undefined)
        : undefined;
      setError(detail ?? '请求失败。请确认后端、数据库和 LLM 配置。');
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="lesson-page chat-page">
      <div className="lesson-hero"><Tag color="cyan">LIVE API</Tag><Title level={2}>Agent 对话工作台</Title><Paragraph>对话通过 Spring AI 调用配置的模型，消息历史保存在 PostgreSQL。模型调用和工具执行由后端管理。</Paragraph></div>
      <Card className="lesson-card chat-card">
        <div className="chat-messages">
          {messages.length === 0 && <div className="chat-empty"><RobotOutlined /><Title level={4}>开始一次 Agent 对话</Title><Text type="secondary">试着问：企业级 Agent Runtime 需要处理哪些异常？</Text></div>}
          <List split={false} dataSource={messages} renderItem={(item) => (
            <List.Item className={item.role === 'user' ? 'chat-user' : 'chat-assistant'}>
              <div className="chat-avatar">{item.role === 'user' ? <UserOutlined /> : <RobotOutlined />}</div>
              <div className="chat-bubble"><Text strong>{item.role === 'user' ? '你' : 'Agent'}</Text><Paragraph className="multiline-text">{item.content}</Paragraph></div>
            </List.Item>
          )} />
          {loading && <div className="chat-loading"><Spin size="small" /> <Text type="secondary">Agent 正在处理...</Text></div>}
        </div>
        {error && <Alert type="error" showIcon message={error} />}
        <Space.Compact className="chat-input" style={{ width: '100%' }}>
          <Input.TextArea autoSize={{ minRows: 1, maxRows: 4 }} value={input} onChange={(event) => setInput(event.target.value)} onPressEnter={(event) => { if (!event.shiftKey) { event.preventDefault(); void sendMessage(); } }} placeholder="输入你的问题，Enter 发送，Shift+Enter 换行" />
          <Button type="primary" icon={<SendOutlined />} loading={loading} onClick={() => void sendMessage()}>发送</Button>
        </Space.Compact>
        {conversationId && <Text type="secondary">会话 ID：{conversationId}</Text>}
      </Card>
    </main>
  );
}
