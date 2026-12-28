import { useCallback, useEffect, useState } from 'react';
import { Alert, Button, Card, Form, Input, InputNumber, List, Modal, Select, Space, Table, Tag, Typography, message } from 'antd';
import type { ColumnsType } from 'antd/es/table';
import { CheckOutlined, PauseOutlined, PlayCircleOutlined, PlusOutlined, SaveOutlined, StopOutlined } from '@ant-design/icons';
import { createTask, getTasks, taskAction, getTaskCheckpoints, saveTaskCheckpoint } from '../api/taskApi';
import type { AgentTask, AgentTaskCheckpoint } from '../types/task';

const { Title, Paragraph, Text } = Typography;

const statusColor: Record<string, string> = {
  PENDING: 'default', RUNNING: 'processing', PAUSED: 'warning',
  WAITING_APPROVAL: 'gold', SUCCEEDED: 'success', FAILED: 'error', CANCELLED: 'default',
};

/** Task console for state-machine learning; task state and checkpoints are persisted in PostgreSQL. */
export function TaskManagementPage() {
  const [tasks, setTasks] = useState<AgentTask[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string>();
  const [createOpen, setCreateOpen] = useState(false);
  const [checkpointOpen, setCheckpointOpen] = useState(false);
  const [selectedTask, setSelectedTask] = useState<AgentTask>();
  const [checkpoints, setCheckpoints] = useState<AgentTaskCheckpoint[]>([]);
  const [form] = Form.useForm<{ title: string; description: string }>();
  const [checkpointForm] = Form.useForm<{ stepCode: string; stepOrder: number; status: string; output: string }>();

  const refresh = useCallback(async () => {
    setLoading(true);
    try { setTasks(await getTasks()); setError(undefined); }
    catch { setError('任务列表加载失败，请检查后端和数据库。'); }
    finally { setLoading(false); }
  }, []);

  useEffect(() => { void refresh(); }, [refresh]);

  async function runAction(task: AgentTask, action: string) {
    try { await taskAction(task.id, action); await refresh(); }
    catch (requestError) {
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
    try { setCheckpoints(await getTaskCheckpoints(task.id)); }
    catch { setError('Checkpoint 读取失败'); }
  }

  async function submitCheckpoint() {
    if (!selectedTask) return;
    const values = await checkpointForm.validateFields();
    try {
      await saveTaskCheckpoint(selectedTask.id, values);
      message.success('Checkpoint 已保存');
      checkpointForm.resetFields();
      setCheckpoints(await getTaskCheckpoints(selectedTask.id));
    } catch (cause) {
      message.error(cause instanceof Error ? cause.message : 'Checkpoint 保存失败');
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
      {task.status === 'RUNNING' && <Button size="small" onClick={() => void runAction(task, 'complete')}>标记完成</Button>}
      <Button size="small" icon={<SaveOutlined />} onClick={() => void openCheckpointPanel(task)}>Checkpoint</Button>
    </Space> },
  ];

  return (
    <main className="lesson-page">
      <div className="lesson-hero"><Tag color="cyan">STATE MACHINE · CHECKPOINT</Tag><Title level={2}>长任务与人工审批</Title><Paragraph>任务状态和每一步的 Checkpoint 都持久化在 PostgreSQL。暂停后可以读取最近一次保存的步骤状态，为 Worker 恢复执行提供依据。</Paragraph></div>
      <Card className="lesson-card">
        <Space style={{ width: '100%', justifyContent: 'space-between' }}><Title level={4}>任务列表</Title><Button type="primary" icon={<PlusOutlined />} onClick={() => setCreateOpen(true)}>新建任务</Button></Space>
        {error && <Alert type="error" showIcon message={error} style={{ marginBottom: 16 }} />}
        <Table rowKey="id" loading={loading} columns={columns} dataSource={tasks} pagination={{ pageSize: 8 }} scroll={{ x: 1100 }} />
      </Card>
      <Card className="lesson-card"><Title level={4}>状态转换原则</Title><Paragraph className="multiline-text">PENDING → RUNNING → PAUSED / WAITING_APPROVAL / SUCCEEDED / FAILED / CANCELLED。Service 校验允许的转换，SQL 使用旧状态作为更新条件，避免并发状态覆盖。Checkpoint 记录 stepCode、stepOrder、状态和输出快照。</Paragraph></Card>
      <Modal title="创建长任务" open={createOpen} onCancel={() => setCreateOpen(false)} onOk={() => void submitCreate()} okText="创建">
        <Form form={form} layout="vertical">
          <Form.Item name="title" label="任务名称" rules={[{ required: true, message: '请输入任务名称' }]}><Input maxLength={200} /></Form.Item>
          <Form.Item name="description" label="任务描述" rules={[{ required: true, message: '请输入任务描述' }]}><Input.TextArea rows={4} maxLength={4000} /></Form.Item>
        </Form>
      </Modal>
      <Modal title={`任务 Checkpoint：${selectedTask?.title ?? ''}`} open={checkpointOpen} onCancel={() => setCheckpointOpen(false)} footer={null} width={760}>
        <List size="small" dataSource={checkpoints} locale={{ emptyText: '尚未保存 Checkpoint' }} renderItem={(item) => <List.Item><div><Text strong>{item.stepOrder}. {item.stepCode}</Text> <Tag>{item.status}</Tag><Paragraph className="multiline-text">{item.output || '无输出快照'}</Paragraph></div></List.Item>} />
        {selectedTask && ['RUNNING', 'PAUSED'].includes(selectedTask.status) && <>
          <Title level={5}>保存当前步骤快照</Title>
          <Form form={checkpointForm} layout="vertical" initialValues={{ status: 'COMPLETED', output: '{}' }}>
            <Form.Item name="stepCode" label="步骤编码" rules={[{ required: true }]}><Input maxLength={100} /></Form.Item>
            <Form.Item name="stepOrder" label="步骤顺序" rules={[{ required: true }]}><InputNumber min={0} style={{ width: '100%' }} /></Form.Item>
            <Form.Item name="status" label="步骤状态" rules={[{ required: true }]}><Select options={[{ value: 'STARTED' }, { value: 'COMPLETED' }, { value: 'FAILED' }]} /></Form.Item>
            <Form.Item name="output" label="JSON 或文本快照"><Input.TextArea rows={4} maxLength={20000} /></Form.Item>
            <Button type="primary" onClick={() => void submitCheckpoint()}>保存 Checkpoint</Button>
          </Form>
        </>}
      </Modal>
    </main>
  );
}
