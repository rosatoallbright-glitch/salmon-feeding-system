import { Button, Popconfirm, Tag, Typography, Upload } from 'antd';
import { DeleteOutlined, UploadOutlined } from '@ant-design/icons';

import { useDeleteDoc, useKnowledgeDocs, useUploadDoc } from '../hooks/use-knowledge';
import { DataTable, SectionCard, StatusBadge } from '../components/ui';

const statusColor: Record<string, string> = {
  pending: '#f59e0b',
  processing: '#0ea5e9',
  ready: '#10b981',
  error: '#ef4444',
};
const statusLabel: Record<string, string> = {
  pending: '待处理',
  processing: '处理中',
  ready: '就绪',
  error: '失败',
};

export default function KnowledgeBase() {
  const { data: docs, isLoading } = useKnowledgeDocs();
  const uploadDoc = useUploadDoc();
  const deleteDoc = useDeleteDoc();

  return (
    <div>
      <Typography.Title level={4}>知识库管理</Typography.Title>

      <SectionCard title="上传知识文档" style={{ marginBottom: 24 }}>
        <Upload
          accept=".md,.txt"
          showUploadList={false}
          beforeUpload={(file) => {
            uploadDoc.mutate(file);
            return false;
          }}
        >
          <Button icon={<UploadOutlined />} loading={uploadDoc.isPending}>
            上传 Markdown / TXT
          </Button>
        </Upload>
      </SectionCard>

      <DataTable
        data={(docs ?? []) as any[]}
        loading={isLoading}
        emptyText="暂无知识文档"
        columns={[
          { title: '文件名', dataIndex: 'filename', key: 'filename' },
          {
            title: '标题',
            dataIndex: 'title',
            key: 'title',
            render: (v: string | null) => v || '—',
          },
          { title: '类型', dataIndex: 'file_type', key: 'file_type', width: 80 },
          { title: '分块数', dataIndex: 'chunk_count', key: 'chunk_count', width: 80 },
          {
            title: '状态',
            dataIndex: 'status',
            key: 'status',
            width: 100,
            render: (s: string) => (
              <Tag color={statusColor[s] || '#8b8b8b'}>{statusLabel[s] || s}</Tag>
            ),
          },
          { title: '上传时间', dataIndex: 'uploaded_at', key: 'uploaded_at', width: 180 },
          {
            title: '操作',
            key: 'action',
            width: 80,
            render: (_: unknown, r: any) => (
              <Popconfirm title="确认删除？" onConfirm={() => deleteDoc.mutate(r.id)}>
                <Button danger size="small" icon={<DeleteOutlined />} />
              </Popconfirm>
            ),
          },
        ]}
      />
    </div>
  );
}
