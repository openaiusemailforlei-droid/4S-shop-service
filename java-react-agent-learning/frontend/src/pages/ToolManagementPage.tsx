import { useEffect, useState } from 'react';
import { Alert, Card, Skeleton, Table, Tag, Typography } from 'antd';
import { getToolCatalog, type ToolCatalog } from '../api/toolApi';

const { Title, Paragraph, Text } = Typography;


/** Read-only catalog of model-exposed local tools and MCP client configuration. */
export function ToolManagementPage() {
  const [catalog, setCatalog] = useState<ToolCatalog>();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string>();

  useEffect(() => {
    let active = true;
    getToolCatalog()
      .then(data => { if (active) setCatalog(data); })
      .catch(() => { if (active) setError('工具目录读取失败，请检查后端。'); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, []);

  return (
    <main className="lesson-page">
      <div className="lesson-hero"><Tag color="cyan">TOOLS · MCP</Tag><Title level={2}>Tools 与 MCP 管理</Title><Paragraph>查看当前 Agent 暴露给模型的本地工具，以及可选 MCP Client 配置。当前页面是只读目录，避免在没有身份认证和权限审批时允许在线修改生产工具。</Paragraph></div>
      <Card className="lesson-card">
        <Title level={4}>本地工具目录</Title>
        {loading ? <Skeleton active /> : error ? <Alert type="error" showIcon message={error} /> : (
          <Table rowKey="name" pagination={false} dataSource={catalog?.localTools ?? []} columns={[
            { title: 'Tool Name', dataIndex: 'name', key: 'name' },
            { title: '说明', dataIndex: 'description', key: 'description' },
            { title: '权限级别', dataIndex: 'permissionLevel', key: 'permissionLevel', render: (value: string) => <Tag color="success">{value}</Tag> },
            { title: '来源', dataIndex: 'source', key: 'source' },
          ]} />
        )}
      </Card>
      <Card className="lesson-card">
        <Title level={4}>MCP Client</Title>
        {catalog && <>
          <Tag color={catalog.mcpEnabled ? 'success' : 'default'}>{catalog.mcpEnabled ? '客户端配置已启用' : '客户端配置未启用'}</Tag>
          <Paragraph><Text type="secondary">Streamable HTTP Server URL：</Text>{catalog.mcpServerUrl}</Paragraph>
          <Paragraph><Text type="secondary">服务端允许调用的 MCP Tools：</Text>{catalog.allowedMcpTools.length ? catalog.allowedMcpTools.join(", ") : "当前未配置 allowlist，因此不会向模型暴露外部 MCP Tools。"}</Paragraph>
          <Paragraph type="secondary">{catalog.note}</Paragraph>
        </>}
      </Card>
      <Card className="lesson-card"><Title level={4}>企业级工具治理要求</Title><Paragraph className="multiline-text">工具必须有稳定名称、JSON Schema、权限级别、租户范围、超时、重试策略、幂等要求、审计字段和风险等级。模型只负责提出调用意图；Runtime 在服务端校验参数和权限后才允许执行。高风险写操作应经过人工审批，不能因为工具已通过 MCP 暴露就默认可信。</Paragraph></Card>
    </main>
  );
}
