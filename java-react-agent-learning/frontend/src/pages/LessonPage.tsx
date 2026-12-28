import { useEffect, useState } from 'react';
import { Alert, Button, Card, Divider, Skeleton, Tag, Typography } from 'antd';
import { ArrowLeftOutlined, CodeOutlined, QuestionCircleOutlined, ReadOutlined } from '@ant-design/icons';
import { useNavigate, useParams } from 'react-router-dom';
import { getLesson } from '../api/lessonApi';
import type { LearningLesson } from '../types/lesson';

const { Title, Paragraph, Text } = Typography;

/** Lesson page renders objectives, concepts, runtime flow, code and interview practice. */
export function LessonPage() {
  const { moduleCode = '' } = useParams();
  const navigate = useNavigate();
  const [lesson, setLesson] = useState<LearningLesson>();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string>();

  useEffect(() => {
    let active = true;
    setLoading(true);
    getLesson(moduleCode)
      .then((data) => { if (active) setLesson(data); })
      .catch(() => { if (active) setError('课程内容加载失败，请检查后端服务和数据库初始化。'); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [moduleCode]);

  if (loading) return <Skeleton active paragraph={{ rows: 8 }} />;
  if (error || !lesson) return <Alert type="error" showIcon message={error ?? '课程不存在'} />;

  return (
    <main className="lesson-page">
      <Button type="text" icon={<ArrowLeftOutlined />} onClick={() => navigate('/')}>返回学习路线</Button>
      <div className="lesson-hero"><Tag color="cyan">STEP BY STEP</Tag><Title level={2}>{lesson.lessonTitle}</Title><Paragraph>先理解概念，再看执行流程和代码，最后练习如何向面试官解释。</Paragraph></div>
      <Card className="lesson-card"><Title level={4}><ReadOutlined /> 本课学习目标</Title><Paragraph>{lesson.learningObjectives}</Paragraph></Card>
      <Card className="lesson-card"><Title level={4}>核心概念</Title><Paragraph className="multiline-text">{lesson.keyConcepts}</Paragraph></Card>
      <Card className="lesson-card"><Title level={4}>运行流程</Title><Paragraph className="multiline-text">{lesson.executionFlow}</Paragraph></Card>
      <Card className="lesson-card"><Title level={4}><CodeOutlined /> 代码示例</Title><pre className="code-panel"><code>{lesson.codeExample}</code></pre></Card>
      <Card className="lesson-card interview-card">
        <Title level={4}><QuestionCircleOutlined /> 面试练习</Title>
        <Text strong>{lesson.interviewQuestion}</Text><Divider />
        <Paragraph className="multiline-text">{lesson.interviewAnswer}</Paragraph>
      </Card>
    </main>
  );
}
