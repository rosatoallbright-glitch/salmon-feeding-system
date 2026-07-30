import { Plus, Waves } from 'lucide-react';
import {
  Button,
  DatePicker,
  Form,
  Input,
  InputNumber,
  Modal,
  Popconfirm,
  Select,
  Space,
  Typography,
  message,
} from 'antd';
import { useState } from 'react';
import dayjs from 'dayjs';

import { useCreatePool, useDeletePool, usePools, useUpdatePool } from '../hooks/use-pools';
import { StatusBadge, DataTable } from '../components/ui';
import type { Pool, PoolStatus } from '../types';
import type { ColumnsType } from '../components/ui';

const statusOptions: { value: PoolStatus; label: string }[] = [
  { value: 'empty', label: '空闲' },
  { value: 'stocked', label: '已放养' },
  { value: 'active', label: '活跃' },
  { value: 'harvested', label: '已收获' },
];

const poolColumns: ColumnsType<Pool> = [
  { title: '名称', dataIndex: 'name', key: 'name', width: 140 },
  { title: '区域', dataIndex: 'zone', key: 'zone', width: 80 },
  { title: '鱼种', dataIndex: 'fish_species', key: 'fish_species', width: 120 },
  {
    title: '放养日期',
    dataIndex: 'stocking_date',
    key: 'stocking_date',
    width: 120,
  },
  {
    title: '放养尾数',
    dataIndex: 'stocking_count',
    key: 'stocking_count',
    width: 100,
    render: (v: number) => v.toLocaleString(),
  },
  {
    title: '均重(g)',
    dataIndex: 'current_avg_weight',
    key: 'current_avg_weight',
    width: 100,
  },
  {
    title: '状态',
    dataIndex: 'status',
    key: 'status',
    width: 100,
    render: (s: PoolStatus) => {
      const map: Record<string, 'good' | 'warn' | 'info' | 'muted'> = {
        active: 'good',
        stocked: 'info',
        empty: 'muted',
        harvested: 'warn',
      };
      const labelMap: Record<string, string> = {
        active: '活跃',
        stocked: '已放养',
        empty: '空闲',
        harvested: '已收获',
      };
      return <StatusBadge status={map[s] || 'muted'} label={labelMap[s] || s} />;
    },
  },
];

export default function PoolList() {
  const { data: pools, isLoading } = usePools();
  const createPool = useCreatePool();
  const updatePool = useUpdatePool();
  const deletePool = useDeletePool();

  const [modalOpen, setModalOpen] = useState(false);
  const [editingPool, setEditingPool] = useState<Pool | null>(null);
  const [form] = Form.useForm();

  const openCreate = () => {
    setEditingPool(null);
    form.resetFields();
    form.setFieldsValue({
      zone: 'A区',
      fish_species: '大西洋鲑',
      status: 'stocked',
    });
    setModalOpen(true);
  };

  const openEdit = (pool: Pool) => {
    setEditingPool(pool);
    form.setFieldsValue({
      name: pool.name,
      zone: pool.zone,
      fish_species: pool.fish_species,
      stocking_date: pool.stocking_date ? dayjs(pool.stocking_date) : null,
      stocking_count: pool.stocking_count,
      initial_avg_weight: pool.initial_avg_weight,
      current_avg_weight: pool.current_avg_weight,
      status: pool.status,
    });
    setModalOpen(true);
  };

  const handleSubmit = async () => {
    const values = await form.validateFields();
    const payload = {
      ...values,
      stocking_date: values.stocking_date
        ? dayjs(values.stocking_date).format('YYYY-MM-DD')
        : undefined,
    };
    if (editingPool) {
      await updatePool.mutateAsync({ id: editingPool.id, ...payload });
      message.success('养殖池已更新');
    } else {
      await createPool.mutateAsync(payload);
      message.success('养殖池已创建');
    }
    setModalOpen(false);
  };

  const actionColumn: ColumnsType<Pool>[0] = {
    title: '操作',
    key: 'actions',
    width: 140,
    render: (_: unknown, record: Pool) => (
      <Space>
        <Button type="link" size="small" onClick={() => openEdit(record)}>
          编辑
        </Button>
        <Popconfirm
          title="确定删除该养殖池？"
          onConfirm={async () => {
            await deletePool.mutateAsync(record.id);
            message.success('已删除');
          }}
        >
          <Button type="link" size="small" danger>
            删除
          </Button>
        </Popconfirm>
      </Space>
    ),
  };

  return (
    <Space orientation="vertical" size="large" style={{ width: '100%' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          <Typography.Text type="secondary">管理</Typography.Text>
          <Typography.Title level={3} style={{ margin: 0 }}>
            养殖池
          </Typography.Title>
        </div>
        <Button type="primary" icon={<Plus size={16} />} onClick={openCreate}>
          创建养殖池
        </Button>
      </div>

      <DataTable<Pool>
        columns={[...poolColumns, actionColumn]}
        data={pools || []}
        loading={isLoading}
        emptyText="暂无养殖池，点击上方按钮创建"
      />

      <Modal
        title={editingPool ? '编辑养殖池' : '创建养殖池'}
        open={modalOpen}
        onOk={handleSubmit}
        onCancel={() => setModalOpen(false)}
        confirmLoading={createPool.isPending || updatePool.isPending}
        width={560}
      >
        <Form form={form} layout="vertical" style={{ marginTop: 16 }}>
          <Form.Item name="name" label="名称" rules={[{ required: true }]}>
            <Input maxLength={50} placeholder="如 A1 号池" />
          </Form.Item>
          <Form.Item name="zone" label="区域" rules={[{ required: true }]}>
            <Input maxLength={50} />
          </Form.Item>
          <Form.Item name="fish_species" label="鱼种" rules={[{ required: true }]}>
            <Input maxLength={50} />
          </Form.Item>
          <Form.Item name="stocking_date" label="放养日期" rules={[{ required: true }]}>
            <DatePicker style={{ width: '100%' }} />
          </Form.Item>
          <Form.Item name="stocking_count" label="放养尾数" rules={[{ required: true }]}>
            <InputNumber style={{ width: '100%' }} min={1} />
          </Form.Item>
          <Form.Item name="initial_avg_weight" label="初始均重(g)" rules={[{ required: true }]}>
            <InputNumber style={{ width: '100%' }} min={0.01} step={0.1} />
          </Form.Item>
          <Form.Item name="current_avg_weight" label="当前均重(g)">
            <InputNumber style={{ width: '100%' }} min={0.01} step={0.1} />
          </Form.Item>
          <Form.Item name="status" label="状态">
            <Select options={statusOptions} />
          </Form.Item>
        </Form>
      </Modal>
    </Space>
  );
}
