import { useCallback, useEffect, useState } from 'react';
import { Alert, Button, Card, Form, Input, List, Modal, Space, Table, Tag, Typography } from 'antd';
import type { ColumnsType } from 'antd/es/table';
import { CheckOutlined, PauseOutlined, PlayCircleOutlined, PlusOutlined, StopOutlined } from '@ant-design/icons';
import { createTask, getTasks, taskAction, getTaskCheckpoints, getTaskSagaEffects, getTaskCompensations, compensateTaskEffect } from '../api/taskApi';
import type { AgentTask, AgentTaskCheckpoint, AgentTaskEffect, AgentTaskCompensation } from '../types/task';

const { Title, Paragraph, Text } = Typography;

const statusColor: Record<string, string> = {
  PENDING: 'default', RUNNING: 'processing', PAUSED: 'warning',
  WAITING_APPROVAL: 'gold', SUCCEEDED: 'success', FAILED: 'error', CANCELLED: 'default',
};

/** Task console for a persisted state machine and asynchronous checkpointed worker. */
export function TaskManagementPage() {
  const [tasks, setTasks] = useState<AgentTask[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string>();
  const [createOpen, setCreateOpen] = useState(false);
  const [checkpointOpen, setCheckpointOpen] = useState(false);
  const [selectedTask, setSelectedTask] = useState<AgentTask>();
  const [checkpoints, setCheckpoints] = useState<AgentTaskCheckpoint[]>([]);
  const [effects, setEffects] = useState<AgentTaskEffect[]>([]);
  const [compensations, setCompensations] = useState<AgentTaskCompensation[]>([]);
  const [form] = Form.useForm<{ title: string; description: string }>();

  const refresh = useCallback(async () => {
    setLoading(true);
    try { setTasks(await getTasks()); setError(undefined); }
    catch { setError('任务列表加载失败，请检查后端和数据库。'); }
    finally { setLoading(false); }
  }, []);

  useEffect(() => { void refresh(); }, [refresh]);

  // Poll only while tasks are active; the worker advances one checkpoint per poll cycle.
  useEffect(() => {
    if (!tasks.some((task) => task.status === 'RUNNING')) return;
    const timer = window.setInterval(() => { void refresh(); }, 2_000);
    return () => window.clearInterval(timer);
  }, [tasks, refresh]);

  useEffect(() => {
    if (!checkpointOpen || !selectedTask) return;
    const loadCheckpoints = () => getTaskCheckpoints(selectedTask.id)
      .then(setCheckpoints)
      .catch(() => setError('Checkpoint 读取失败'));
    void loadCheckpoints();
    const timer = window.setInterval(() => { void loadCheckpoints(); }, 2_000);
    return () => window.clearInterval(timer);
  }, [checkpointOpen, selectedTask]);

  async function runAction(task: AgentTask, action: string) {
    try {
      await taskAction(task.id, action);
      await refresh();
    } catch (requestError) {
      const detail = requestError instanceof Error ? requestError.message : '状态转换失败';
      setError(detail);
    }
  }

  async function submitCreate() {
    const values = await form.validateFields();
    await createTask(values.title, values.description);
    setCreateOpen(false);
    form.resetFields();
    await refresh();
  }

  async function openCheckpointPanel(task: AgentTask) {
    setSelectedTask(task);
    setCheckpointOpen(true);
    try {
      const [checkpointRows, effectRows, compensationRows] = await Promise.all([
        getTaskCheckpoints(task.id), getTaskSagaEffects(task.id), getTaskCompensations(task.id),
      ]);
      setCheckpoints(checkpointRows);
      setEffects(effectRows);
      setCompensations(compensationRows);
    } catch { setError('执行轨迹读取失败'); }
  }

  async function runCompensation(effectId: number) {
    if (!selectedTask) return;
    try {
      await compensateTaskEffect(selectedTask.id, effectId);
      const [effectRows, compensationRows] = await Promise.all([
        getTaskSagaEffects(selectedTask.id), getTaskCompensations(selectedTask.id),
      ]);
      setEffects(effectRows);
      setCompensations(compensationRows);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Saga 补偿失败');
    }
  }

  const columns: ColumnsType<AgentTask> = [
    { title: '任务', dataIndex: 'title', key: 'title', render: (_: string, task) => <><Text strong>{task.title}</Text><br /><Text type="secondary">{task.description}</Text></> },
    { title: '状态', dataIndex: 'status', key: 'status', render: (status: string) => <Tag color={statusColor[status] ?? 'default'}>{status}</Tag> },
    { title: '当前步骤', dataIndex: 'currentStep', key: 'currentStep' },
    { title: '操作', key: 'actions', render: (_: unknown, task) => <Space wrap>
      {task.status === 'PENDING' && <Button size="small" icon={<PlayCircleOutlined />} onClick={() => void runAction(task, 'start')}>启动</Button>}
      {task.status === 'RUNNING' && <Button size="small" icon={<PauseOutlined />} onClick={() => void runAction(task, 'pause')}>暂停</Button>}
      {task.status === 'RUNNING' && <Button size="small" onClick={() => void runAction(task, 'request-approval')}>请求审批</Button>}
      {task.status === 'WAITING_APPROVAL' && <Button size="small" type="primary" icon={<CheckOutlined />} onClick={() => void runAction(task, 'approve')}>批准</Button>}
      {task.status === 'WAITING_APPROVAL' && <Button size="small" danger onClick={() => void runAction(task, 'reject')}>拒绝</Button>}
      {task.status === 'PAUSED' && <Button size="small" icon={<PlayCircleOutlined />} onClick={() => void runAction(task, 'resume')}>恢复</Button>}
      {task.status === 'FAILED' && <Button size="small" onClick={() => void runAction(task, 'retry')}>重试</Button>}
      {['PENDING', 'RUNNING', 'PAUSED', 'WAITING_APPROVAL'].includes(task.status) && <Button size="small" danger icon={<StopOutlined />} onClick={() => void runAction(task, 'cancel')}>取消</Button>}
      <Button size="small" onClick={() => void openCheckpointPanel(task)}>执行轨迹</Button>
    </Space> },
  ];

  return (
    <main className="lesson-page">
      <div className="lesson-hero"><Tag color="cyan">STATE MACHINE · CHECKPOINT · SAGA</Tag><Title level={2}>长任务与人工审批</Title><Paragraph>任务由后台 Worker 执行，每一步的 Checkpoint 都持久化在 PostgreSQL。暂停后可从最后一个已完成步骤继续；任务描述包含 [reserve:SKU-001:2] 时会创建可撤销库存预留；再加入 [simulate-failure] 可以观察失败、Saga 释放库存和重试恢复。</Paragraph></div>
      <Card className="lesson-card">
        <Space style={{ width: '100%', justifyContent: 'space-between' }}><Title level={4}>任务列表</Title><Button type="primary" icon={<PlusOutlined />} onClick={() => setCreateOpen(true)}>新建任务</Button></Space>
        {error && <Alert type="error" showIcon message={error} style={{ marginBottom: 16 }} />}
        <Table rowKey="id" loading={loading} columns={columns} dataSource={tasks} pagination={{ pageSize: 8 }} scroll={{ x: 1100 }} />
      </Card>
      <Card className="lesson-card"><Title level={4}>状态转换与恢复</Title><Paragraph className="multiline-text">PENDING → RUNNING → PAUSED / WAITING_APPROVAL / SUCCEEDED / FAILED / CANCELLED。Service 校验允许的转换，SQL 使用旧状态作为更新条件。Worker 每完成一个步骤就写入 Checkpoint；恢复时跳过已完成步骤。模拟副作用使用幂等键，失败后执行补偿记录。</Paragraph></Card>
      <Modal title="创建长任务" open={createOpen} onCancel={() => setCreateOpen(false)} onOk={() => void submitCreate()} okText="创建">
        <Form form={form} layout="vertical">
          <Form.Item name="title" label="任务名称" rules={[{ required: true, message: '请输入任务名称' }]}><Input maxLength={200} /></Form.Item>
          <Form.Item name="description" label="任务描述" rules={[{ required: true, message: '请输入任务描述' }]}><Input.TextArea rows={4} maxLength={4000} placeholder="普通任务可填写任意说明；示例：Reserve item [reserve:SKU-001:2] [simulate-failure]" /></Form.Item>
        </Form>
      </Modal>
      <Modal title={`任务执行轨迹：${selectedTask?.title ?? ''}`} open={checkpointOpen} onCancel={() => setCheckpointOpen(false)} footer={null} width={760}>
        <List size="small" dataSource={checkpoints} locale={{ emptyText: 'Worker 尚未保存 Checkpoint' }} renderItem={(item) => <List.Item><div><Text strong>{item.stepOrder + 1}. {item.stepCode}</Text> <Tag color={item.status === 'COMPLETED' ? 'success' : item.status === 'FAILED' ? 'error' : 'processing'}>{item.status}</Tag><Paragraph className="multiline-text">{item.output || '无输出快照'}</Paragraph></div></List.Item>} />
        <Card size="small" title="Saga 副作用"><List size="small" dataSource={effects} locale={{ emptyText: '没有登记可补偿的副作用' }} renderItem={(effect) => <List.Item actions={effect.status === 'APPLIED' ? [<Button size="small" danger onClick={() => void runCompensation(effect.id)}>执行补偿</Button>] : []}><div><Text strong>{effect.effectType}</Text> <Tag color={effect.status === 'COMPENSATED' ? 'success' : 'processing'}>{effect.status}</Tag><Paragraph className="multiline-text">{effect.effectPayload}</Paragraph><Text type="secondary">Idempotency Key: {effect.idempotencyKey}</Text></div></List.Item>} /></Card>
        <Card size="small" title="补偿记录"><List size="small" dataSource={compensations} locale={{ emptyText: '尚无补偿记录' }} renderItem={(item) => <List.Item><div><Text strong>{item.compensationAction}</Text> <Tag color={item.status === 'COMPLETED' ? 'success' : 'warning'}>{item.status}</Tag><Paragraph>{item.errorMessage || '补偿完成'}</Paragraph></div></List.Item>} /></Card>
        <Text type="secondary">Checkpoint 由后台 Worker 写入，前端只读，避免客户端伪造已完成步骤。</Text>
      </Modal>
    </main>
  );
}
