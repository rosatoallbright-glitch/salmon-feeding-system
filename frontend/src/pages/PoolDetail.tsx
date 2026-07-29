import { ArrowLeft, Fish, Plus, Thermometer, Droplets, TestTube } from 'lucide-react';
import {
  Button,
  Card,
  Col,
  DatePicker,
  Form,
  InputNumber,
  Modal,
  Row,
  Space,
  Spin,
  Statistic,
  Tabs,
  Typography,
  message,
} from 'antd';
import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';

import EnvChart from '../components/EnvChart';
import { StatusBadge, DataTable, doStatus, waterTempStatus } from '../components/ui';
import { usePool } from '../hooks/use-pools';
import { useCurrentEnv } from '../hooks/use-environment';
import { useFeedingRecords, useGrowthRecords, useCreateGrowthRecord } from '../hooks/use-feeding';
import type { FeedingRecord, GrowthRecord } from '../types';
import type { ColumnsType } from '../components/ui';
import dayjs from 'dayjs';

const statusMap: Record<string, string> = {
  active: '活跃',
  stocked: '已放养',
  empty: '空闲',
  harvested: '已收获',
};

export default function PoolDetail() {
  const { id } = useParams<{ id: string }>();
  const poolId = id ?? '';

  const { data: pool, isLoading: poolLoading } = usePool(poolId);
  const { data: currentEnv, isLoading: envLoading } = useCurrentEnv(poolId);
  const { data: feedingRecords, isLoading: recordsLoading } = useFeedingRecords(poolId);
  const { data: growthRecords, isLoading: growthLoading } = useGrowthRecords(poolId);
  const createGrowth = useCreateGrowthRecord();

  const [growthModalOpen, setGrowthModalOpen] = useState(false);
  const [growthForm] = Form.useForm();

  if (poolLoading) {
    return (
      <div style={{ textAlign: 'center', padding: 80 }}>
        <Spin size="large" />
      </div>
    );
  }

  if (!pool) {
    return <Typography.Title level={4}>养殖池不存在</Typography.Title>;
  }

  const tempSt = currentEnv?.temperature ? waterTempStatus(currentEnv.temperature) : null;
  const doSt = currentEnv?.dissolved_oxygen ? doStatus(currentEnv.dissolved_oxygen) : null;

  const handleGrowthSubmit = async () => {
    const values = await growthForm.validateFields();
    await createGrowth.mutateAsync({
      pool_id: poolId,
      record_date: values.record_date.format('YYYY-MM-DD'),
      avg_weight: values.avg_weight,
      sample_count: values.sample_count ?? 1,
    });
    message.success('称重记录已保存');
    setGrowthModalOpen(false);
    growthForm.resetFields();
  };

  const openGrowthModal = () => {
    growthForm.resetFields();
    growthForm.setFieldsValue({
      record_date: dayjs(),
      sample_count: 50,
    });
    setGrowthModalOpen(true);
  };

  const feedingColumns: ColumnsType<FeedingRecord> = [
    {
      title: '时间',
      dataIndex: 'record_time',
      key: 'record_time',
      width: 160,
      render: (v: string) => (v ? dayjs(v).format('MM-DD HH:mm') : '-'),
    },
    {
      title: '建议量(kg)',
      dataIndex: 'suggested_amount',
      key: 'suggested_amount',
      width: 100,
      render: (v: number) => v.toFixed(1),
    },
    {
      title: '实际量(kg)',
      dataIndex: 'actual_amount',
      key: 'actual_amount',
      width: 100,
      render: (v: number) => v.toFixed(1),
    },
    {
      title: '偏差',
      dataIndex: 'deviation_rate',
      key: 'deviation_rate',
      width: 90,
      render: (v: number | null) => {
        if (v == null) return '-';
        const color = Math.abs(v) > 15 ? '#d7312a' : '#2a814b';
        return (
          <Typography.Text style={{ color }}>
            {v > 0 ? '+' : ''}
            {Math.round(v * 100) / 100}%
          </Typography.Text>
        );
      },
    },
    {
      title: '异常',
      dataIndex: 'is_abnormal',
      key: 'is_abnormal',
      width: 70,
      render: (v: boolean) =>
        v ? <StatusBadge status="danger" label="是" /> : <StatusBadge status="good" label="否" />,
    },
    { title: '操作员', dataIndex: 'operator', key: 'operator', width: 90 },
  ];

  const growthColumns: ColumnsType<GrowthRecord> = [
    {
      title: '日期',
      dataIndex: 'record_date',
      key: 'record_date',
      width: 120,
    },
    {
      title: '均重(g)',
      dataIndex: 'avg_weight',
      key: 'avg_weight',
      width: 100,
    },
    {
      title: '抽样数',
      dataIndex: 'sample_count',
      key: 'sample_count',
      width: 90,
    },
  ];

  return (
    <Space orientation="vertical" size="large" style={{ width: '100%' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <Space>
          <Link to="/pools">
            <Button type="text" icon={<ArrowLeft size={16} />} />
          </Link>
          <div>
            <Typography.Text type="secondary">#{pool.id.slice(0, 8)}</Typography.Text>
            <Typography.Title level={3} style={{ margin: 0 }}>
              {pool.name}
            </Typography.Title>
          </div>
          <StatusBadge
            status={
              pool.status === 'active'
                ? 'good'
                : pool.status === 'harvested'
                  ? 'warn'
                  : pool.status === 'stocked'
                    ? 'info'
                    : 'muted'
            }
            label={statusMap[pool.status] || pool.status}
          />
        </Space>
        <Link to="/feeding/calculator">
          <Button type="primary" icon={<Fish size={16} />}>
            投喂计算器
          </Button>
        </Link>
      </div>

      <Row gutter={[16, 16]}>
        <Col xs={12} md={6}>
          <Card variant="borderless">
            <Statistic
              title="当前均重"
              value={pool.current_avg_weight}
              suffix="g"
              prefix={<Fish size={18} color="#1664ff" />}
            />
          </Card>
        </Col>
        <Col xs={12} md={6}>
          <Card variant="borderless">
            <Statistic
              title="放养尾数"
              value={pool.stocking_count}
              suffix="尾"
              prefix={<Fish size={18} color="#2a814b" />}
            />
          </Card>
        </Col>
        <Col xs={12} md={6}>
          <Card variant="borderless">
            <Statistic
              title="水温"
              value={currentEnv?.temperature ?? '-'}
              suffix="°C"
              prefix={<Thermometer size={18} color={tempSt === 'good' ? '#2a814b' : '#bd7e00'} />}
              styles={{
                content: {
                  color:
                    tempSt === 'good' ? '#2a814b' : tempSt === 'danger' ? '#d7312a' : '#bd7e00',
                },
              }}
              loading={envLoading}
            />
          </Card>
        </Col>
        <Col xs={12} md={6}>
          <Card variant="borderless">
            <Statistic
              title="溶氧"
              value={currentEnv?.dissolved_oxygen ?? '-'}
              suffix="mg/L"
              prefix={<Droplets size={18} color={doSt === 'good' ? '#1664ff' : '#bd7e00'} />}
              styles={{
                content: {
                  color: doSt === 'good' ? '#1664ff' : doSt === 'danger' ? '#d7312a' : '#bd7e00',
                },
              }}
              loading={envLoading}
            />
          </Card>
        </Col>
      </Row>

      {currentEnv && (
        <Row gutter={[16, 16]}>
          <Col xs={12} md={6}>
            <Card variant="borderless" size="small">
              <Statistic title="pH" value={currentEnv.ph ?? '-'} prefix={<TestTube size={18} />} />
            </Card>
          </Col>
          <Col xs={12} md={6}>
            <Card variant="borderless" size="small">
              <Statistic title="氨氮" value={currentEnv.ammonia_nitrogen ?? '-'} suffix="mg/L" />
            </Card>
          </Col>
          <Col xs={12} md={6}>
            <Card variant="borderless" size="small">
              <Statistic title="数据来源" value={currentEnv.source} />
            </Card>
          </Col>
          <Col xs={12} md={6}>
            <Card variant="borderless" size="small">
              <Statistic
                title="记录时间"
                value={currentEnv.time ? dayjs(currentEnv.time).format('HH:mm:ss') : '-'}
              />
            </Card>
          </Col>
        </Row>
      )}

      <Tabs
        defaultActiveKey="env"
        items={[
          {
            key: 'env',
            label: (
              <span>
                <Droplets size={14} style={{ marginRight: 6 }} />
                环境趋势
              </span>
            ),
            children: <EnvChart poolId={poolId} />,
          },
          {
            key: 'feeding',
            label: (
              <span>
                <Fish size={14} style={{ marginRight: 6 }} />
                投喂记录
              </span>
            ),
            children: (
              <DataTable<FeedingRecord>
                columns={feedingColumns}
                data={feedingRecords || []}
                loading={recordsLoading}
                emptyText="暂无投喂记录"
              />
            ),
          },
          {
            key: 'growth',
            label: (
              <span>
                <Thermometer size={14} style={{ marginRight: 6 }} />
                称重记录
              </span>
            ),
            children: (
              <Space orientation="vertical" size="middle" style={{ width: '100%' }}>
                <Button type="primary" icon={<Plus size={14} />} onClick={openGrowthModal}>
                  新增称重记录
                </Button>
                <DataTable<GrowthRecord>
                  columns={growthColumns}
                  data={growthRecords || []}
                  loading={growthLoading}
                  emptyText="暂无称重记录"
                />
              </Space>
            ),
          },
        ]}
      />

      <Modal
        title="新增称重记录"
        open={growthModalOpen}
        onOk={handleGrowthSubmit}
        onCancel={() => setGrowthModalOpen(false)}
        confirmLoading={createGrowth.isPending}
      >
        <Form form={growthForm} layout="vertical" style={{ marginTop: 16 }}>
          <Form.Item
            name="record_date"
            label="记录日期"
            rules={[{ required: true, message: '请选择日期' }]}
          >
            <DatePicker style={{ width: '100%' }} />
          </Form.Item>
          <Form.Item
            name="avg_weight"
            label="平均体重 (g/尾)"
            rules={[{ required: true, message: '请输入均重' }]}
          >
            <InputNumber
              style={{ width: '100%' }}
              min={0.1}
              step={0.1}
              placeholder="当前单尾平均体重"
            />
          </Form.Item>
          <Form.Item name="sample_count" label="抽样数量">
            <InputNumber style={{ width: '100%' }} min={1} step={1} placeholder="称重样本数量" />
          </Form.Item>
        </Form>
      </Modal>
    </Space>
  );
}
