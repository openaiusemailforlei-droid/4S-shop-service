import { useEffect, useRef, useState } from 'react';
import { Alert, Button, Card, Input, List, Space, Spin, Tag, Typography } from 'antd';
import { SendOutlined, UserOutlined, RobotOutlined, StopOutlined } from '@ant-design/icons';
import axios from 'axios';
import { streamAgentChat, type AgentStreamResult } from '../api/agentStreamApi';

const { Title, Paragraph, Text } = Typography;
interface ChatMessage { role: 'user' | 'assistant'; content: string; }
interface StoredMessage { role: string; content: string; }
interface SummaryVersion { version: number; summaryText: string; summarizedThroughMessageId: number; createdAt: string; }

/** Chat page connected to the LangGraph4j runtime and PostgreSQL-backed conversation history. */
export function AgentChatPage() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [conversationId, setConversationId] = useState<string>();
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string>();
  const [executionTrace, setExecutionTrace] = useState<string[]>([]);
  const [summaryVersions, setSummaryVersions] = useState<SummaryVersion[]>([]);
  const abortControllerRef = useRef<AbortController | null>(null);

  useEffect(() => () => abortControllerRef.current?.abort(), []);

  // Restore the last conversation pointer; the full history remains in PostgreSQL.
  useEffect(() => {
    const savedId = window.localStorage.getItem('agent-learning-conversation-id');
    if (!savedId) return;
    setConversationId(savedId);
    axios.get<StoredMessage[]>(`/api/agent/conversations/${encodeURIComponent(savedId)}/messages`)
      .then((response) => setMessages(response.data
        .filter((item) => item.role === 'user' || item.role === 'assistant')
        .map((item) => ({ role: item.role as ChatMessage['role'], content: item.content }))))
      .catch(() => window.localStorage.removeItem('agent-learning-conversation-id'));
    void loadSummaryVersions(savedId);
  }, []);

  async function loadSummaryVersions(id: string) {
    try {
      const response = await axios.get<SummaryVersion[]>(`/api/agent/conversations/${encodeURIComponent(id)}/summary-history`);
      setSummaryVersions(response.data);
    } catch {
      setSummaryVersions([]);
    }
  }

  async function sendMessage() {
    const message = input.trim();
    if (!message || loading) return;
    setMessages((current) => [
      ...current,
      { role: 'user', content: message },
      { role: 'assistant', content: '' },
    ]);
    setInput('');
    setLoading(true);
    setError(undefined);
    setExecutionTrace([]);
    let completedResult: AgentStreamResult | undefined;
    const controller = new AbortController();
    abortControllerRef.current = controller;
    try {
      await streamAgentChat(
        conversationId,
        message,
        (token) => setMessages((current) => {
          const next = [...current];
          const lastIndex = next.length - 1;
          const lastMessage = next[lastIndex];
          if (lastMessage?.role === 'assistant') {
            next[lastIndex] = { ...lastMessage, content: lastMessage.content + token };
          }
          return next;
        }),
        (result) => {
          completedResult = result;
          setConversationId(result.conversationId);
          window.localStorage.setItem('agent-learning-conversation-id', result.conversationId);
          setExecutionTrace(result.executionTrace ?? []);
        },
        (messageText) => setError(messageText),
        controller.signal,
      );
      if (completedResult) {
        const history = await axios.get<StoredMessage[]>(`/api/agent/conversations/${encodeURIComponent(completedResult.conversationId)}/messages`);
        setMessages(history.data
          .filter((item) => item.role === 'user' || item.role === 'assistant')
          .map((item) => ({ role: item.role as ChatMessage['role'], content: item.content })));
        await loadSummaryVersions(completedResult.conversationId);
      }
    } catch (requestError) {
      if (!completedResult && (controller.signal.aborted || (requestError instanceof DOMException && requestError.name === 'AbortError'))) {
        setMessages((current) => {
          const next = [...current];
          const last = next[next.length - 1];
          if (last?.role === 'assistant') {
            if (last.content.trim()) next[next.length - 1] = { ...last, content: last.content + '\n\n[本次回答已中断，未作为完整回答保存]' };
            else next.pop();
          }
          return next;
        });
        setError('已发送中断请求。服务端会在下一个模型 Token 回调时停止流式生成。');
      } else {
        setError(requestError instanceof Error ? requestError.message : 'Agent 请求失败，请检查服务配置。');
      }
    } finally {
      if (abortControllerRef.current === controller) abortControllerRef.current = null;
      setLoading(false);
    }
  }

  return (
    <main className="lesson-page chat-page">
      <div className="lesson-hero"><Tag color="cyan">LANGGRAPH4J · SPRING AI</Tag><Title level={2}>Agent 对话工作台</Title><Paragraph>用户消息进入 LangGraph4j StateGraph，经过输入校验、上下文准备、模型与工具执行节点后以 SSE 逐段返回。会话历史保存在 PostgreSQL。</Paragraph></div>
      <Card className="lesson-card chat-card">
        <div className="chat-messages">
          {messages.length === 0 && <div className="chat-empty"><RobotOutlined /><Title level={4}>开始一次 Agent 对话</Title><Text type="secondary">试着问：企业级 Agent Runtime 需要处理哪些异常？</Text></div>}
          <List split={false} dataSource={messages} renderItem={(item, index) => (
            <List.Item key={index} className={item.role === 'user' ? 'chat-user' : 'chat-assistant'}>
              <div className="chat-avatar">{item.role === 'user' ? <UserOutlined /> : <RobotOutlined />}</div>
              <div className="chat-bubble"><Text strong>{item.role === 'user' ? '你' : 'Agent 导师'}</Text><Paragraph className="multiline-text">{item.content}</Paragraph></div>
            </List.Item>
          )} />
          {loading && <div className="chat-loading"><Spin size="small" /> <Text type="secondary">Agent 正在流式执行 Graph...</Text></div>}
        </div>
        {error && <Alert type="error" showIcon message={error} />}
        {executionTrace.length > 0 && <Alert type="info" showIcon message="本次 LangGraph4j 执行轨迹" description={executionTrace.join(' → ')} />}
        <Space.Compact className="chat-input" style={{ width: '100%' }}>
          <Input.TextArea autoSize={{ minRows: 1, maxRows: 4 }} value={input} onChange={(event) => setInput(event.target.value)} onPressEnter={(event) => { if (!event.shiftKey) { event.preventDefault(); void sendMessage(); } }} placeholder="输入你的问题，Enter 发送，Shift+Enter 换行" />
          {loading ? <Button danger icon={<StopOutlined />} onClick={() => abortControllerRef.current?.abort()}>中断</Button> : <Button type="primary" icon={<SendOutlined />} onClick={() => void sendMessage()}>发送</Button>}
        </Space.Compact>
        {conversationId && <Card size="small" title="长期记忆摘要版本" style={{ marginTop: 16 }}>
          {summaryVersions.length === 0
            ? <Text type="secondary">会话消息超过 24 条后，系统会逐批生成长期摘要；每个版本都会保留，可用于追踪摘要演进。</Text>
            : <List
                size="small"
                dataSource={summaryVersions}
                renderItem={(version) => (
                  <List.Item>
                    <div>
                      <Text strong>Version {version.version}</Text>
                      <Text type="secondary"> · 已覆盖消息 ID：{version.summarizedThroughMessageId}</Text>
                      <Paragraph className="multiline-text">{version.summaryText}</Paragraph>
                    </div>
                  </List.Item>
                )}
              />}
        </Card>}
        {conversationId && <Text type="secondary">会话 ID：{conversationId}</Text>}
      </Card>
    </main>
  );
}
