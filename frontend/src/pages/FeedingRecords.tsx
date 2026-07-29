import { AlertTriangle, CheckCircle2 } from 'lucide-react';
import { DatePicker, Select, Space, Typography } from 'antd';
import { useState } from 'react';
import dayjs from 'dayjs';

import { DataTable, StatusBadge } from '../components/ui';
import { usePools } from '../hooks/use-pools';
import { useFeedingRecords } from '../hooks/use-feeding';
import type { FeedingRecord } from '../types';
import type { ColumnsType } from '../components/ui';

export default function FeedingRecords() {
  const { data: pools } = usePools();
  const [poolId, setPoolId] = useState<string | undefined>(undefined);
  const [dateRange, setDateRange] = useState<[string, string] | null>(null);

  const from = dateRange?.[0] ? `${dateRange[0]}T00:00:00` : undefined;
  const to = dateRange?.[1] ? `${dateRange[1]}T23:59:59` : undefined;

  const { data: records, isLoading } = useFeedingRecords(poolId, from, to);

  const poolOptions = (pools || []).map((p) => ({
    value: p.id,
    label: p.name,
  }));

  const columns: ColumnsType<FeedingRecord> = [
    {
      title: '时间',
      dataIndex: 'record_time',
      key: 'record_time',
      width: 180,
      render: (v: string) => (v ? dayjs(v).format('YYYY-MM-DD HH:mm') : '-'),
    },
    {
      title: '养殖池',
      key: 'pool',
      width: 120,
      render: (_: unknown, r: FeedingRecord) =>
        pools?.find((p) => p.id === r.pool_id)?.name || r.pool_id.slice(0, 8),
    },
    {
      title: '水温(°C)',
      dataIndex: 'temperature',
      key: 'temperature',
      width: 90,
      render: (v: number) => (v != null ? v.toFixed(1) : '-'),
    },
    {
      title: '均重(g)',
      dataIndex: 'avg_body_weight',
      key: 'avg_body_weight',
      width: 90,
    },
    {
      title: '尾数',
      dataIndex: 'fish_count',
      key: 'fish_count',
      width: 90,
      render: (v: number) => v.toLocaleString(),
    },
    {
      title: '建议量(kg)',
      dataIndex: 'suggested_amount',
      key: 'suggested_amount',
      width: 110,
      render: (v: number) => v.toFixed(1),
    },
    {
      title: '实际量(kg)',
      dataIndex: 'actual_amount',
      key: 'actual_amount',
      width: 110,
      render: (v: number) => v.toFixed(1),
    },
    {
      title: '偏差率',
      dataIndex: 'deviation_rate',
      key: 'deviation_rate',
      width: 100,
      render: (v: number | null) => {
        if (v == null) return '-';
        const pct = Math.round(v * 100) / 100;
        return (
          <Typography.Text
            style={{
              color: Math.abs(v) > 15 ? '#d7312a' : Math.abs(v) > 5 ? '#bd7e00' : '#2a814b',
            }}
          >
            {v > 0 ? '+' : ''}
            {pct}%
          </Typography.Text>
        );
      },
    },
    {
      title: '异常',
      dataIndex: 'is_abnormal',
      key: 'is_abnormal',
      width: 80,
      render: (v: boolean) =>
        v ? (
          <StatusBadge status="danger" label="异常" />
        ) : (
          <StatusBadge status="good" label="正常" />
        ),
    },
    {
      title: '操作员',
      dataIndex: 'operator',
      key: 'operator',
      width: 100,
    },
  ];

  return (
    <Space orientation="vertical" size="large" style={{ width: '100%' }}>
      <div>
        <Typography.Text type="secondary">记录</Typography.Text>
        <Typography.Title level={3} style={{ margin: 0 }}>
          投喂记录
        </Typography.Title>
      </div>

      <Space wrap>
        <Select
          value={poolId}
          onChange={(v) => setPoolId(v)}
          style={{ width: 200 }}
          placeholder="选择养殖池"
          allowClear
          options={poolOptions}
        />
        <DatePicker.RangePicker
          onChange={(dates) => {
            if (dates && dates[0] && dates[1]) {
              setDateRange([dates[0].format('YYYY-MM-DD'), dates[1].format('YYYY-MM-DD')]);
            } else {
              setDateRange(null);
            }
          }}
          placeholder={['开始日期', '结束日期']}
        />
      </Space>

      <DataTable<FeedingRecord>
        columns={columns}
        data={records || []}
        loading={isLoading}
        emptyText="暂无投喂记录"
        rowKey="id"
      />
    </Space>
  );
}
