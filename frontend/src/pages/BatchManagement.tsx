import {
  Button,
  DatePicker,
  Form,
  Input,
  InputNumber,
  Modal,
  Select,
  Statistic,
  Tag,
  Typography,
  Row,
  Col,
  message,
} from 'antd';
import { useState } from 'react';
import dayjs from 'dayjs';

import { SectionCard, DataTable } from '../components/ui';
import { useBatches, useCreateBatch, useHarvestBatch } from '../hooks/use-batches';
import { usePools } from '../hooks/use-pools';
import type { Batch, Pool } from '../types';

const statusColor: Record<string, string> = {
  active: '#10b981',
  completed: '#3b82f6',
  cancelled: '#8b8b8b',
};
const statusLabel: Record<string, string> = {
  active: '进行中',
  completed: '已完成',
  cancelled: '已取消',
};

export default function BatchManagement() {
  const { data: batches, isLoading } = useBatches();
  const { data: pools } = usePools();
  const createBatch = useCreateBatch();
  const harvestBatch = useHarvestBatch();

  const [createOpen, setCreateOpen] = useState(false);
  const [harvestOpen, setHarvestOpen] = useState<Batch | null>(null);
  const [form] = Form.useForm();
  const [harvestForm] = Form.useForm();

  return (
    <div>
      <Typography.Title level={4}>养殖批次管理</Typography.Title>

      <Button type="primary" onClick={() => setCreateOpen(true)} style={{ marginBottom: 16 }}>
        新建批次
      </Button>

      <DataTable
        data={(batches ?? []) as any[]}
        loading={isLoading}
        emptyText="暂无批次"
        columns={[
          { title: '批次名', dataIndex: 'name', key: 'name' },
          {
            title: '关联池',
            dataIndex: 'pool_id',
            key: 'pool_id',
            width: 100,
            render: (v: string | null) => (v ? v.slice(0, 8) : '—'),
          },
          { title: '开始日期', dataIndex: 'start_date', key: 'start_date', width: 120 },
          {
            title: '结束日期',
            dataIndex: 'end_date',
            key: 'end_date',
            width: 120,
            render: (v: string | null) => v || '—',
          },
          {
            title: '初始尾数',
            dataIndex: 'initial_fish_count',
            key: 'initial_fish_count',
            width: 100,
          },
          {
            title: '初始均重(g)',
            dataIndex: 'initial_avg_weight',
            key: 'initial_avg_weight',
            width: 100,
          },
          { title: '死亡数', dataIndex: 'mortality_count', key: 'mortality_count', width: 80 },
          {
            title: '状态',
            dataIndex: 'status',
            key: 'status',
            width: 100,
            render: (s: string) => <Tag color={statusColor[s]}>{statusLabel[s] || s}</Tag>,
          },
          {
            title: '操作',
            key: 'action',
            width: 120,
            render: (_: unknown, r: Batch) =>
              r.status === 'active' ? (
                <Button
                  size="small"
                  onClick={() => {
                    setHarvestOpen(r);
                    harvestForm.resetFields();
                  }}
                >
                  收获
                </Button>
              ) : null,
          },
        ]}
      />

      <Modal
        title="新建批次"
        open={createOpen}
        onCancel={() => setCreateOpen(false)}
        onOk={() =>
          form.validateFields().then((v) => {
            createBatch.mutate({
              ...v,
              start_date: v.start_date.format('YYYY-MM-DD'),
            });
            setCreateOpen(false);
            form.resetFields();
          })
        }
      >
        <Form form={form} layout="vertical">
          <Form.Item name="name" label="批次名" rules={[{ required: true }]}>
            <Input />
          </Form.Item>
          <Form.Item name="pool_id" label="关联养殖池">
            <Select
              options={(pools ?? []).map((p: Pool) => ({ value: p.id, label: p.name }))}
              allowClear
            />
          </Form.Item>
          <Form.Item name="start_date" label="开始日期" rules={[{ required: true }]}>
            <DatePicker />
          </Form.Item>
          <Form.Item name="initial_fish_count" label="初始尾数" rules={[{ required: true }]}>
            <InputNumber min={1} style={{ width: '100%' }} />
          </Form.Item>
          <Form.Item name="initial_avg_weight" label="初始均重(g)" rules={[{ required: true }]}>
            <InputNumber min={0.1} style={{ width: '100%' }} />
          </Form.Item>
        </Form>
      </Modal>

      <Modal
        title={`收获批次: ${harvestOpen?.name ?? ''}`}
        open={!!harvestOpen}
        onCancel={() => setHarvestOpen(null)}
        onOk={() =>
          harvestForm.validateFields().then((v) => {
            harvestBatch.mutate({ id: harvestOpen!.id, data: v });
            setHarvestOpen(null);
          })
        }
      >
        <Form form={harvestForm} layout="vertical">
          <Form.Item name="final_fish_count" label="收获尾数" rules={[{ required: true }]}>
            <InputNumber min={1} style={{ width: '100%' }} />
          </Form.Item>
          <Form.Item name="final_avg_weight" label="收获均重(g)" rules={[{ required: true }]}>
            <InputNumber min={0.1} style={{ width: '100%' }} />
          </Form.Item>
          <Form.Item name="mortality_count" label="累计死亡数">
            <InputNumber min={0} style={{ width: '100%' }} />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
}
