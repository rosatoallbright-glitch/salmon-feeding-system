import {
  Badge,
  Button,
  Input,
  Select,
  Space,
  Tag,
  Typography,
  message,
  Popconfirm,
  Row,
  Col,
} from 'antd';
import { Bell, CheckCircle, RotateCcw } from 'lucide-react';
import { useState } from 'react';
import dayjs from 'dayjs';

import { DataTable, SectionCard } from '../components/ui';
import { useAcknowledgeAlert, useAlerts, useRecoverAlert } from '../hooks/use-alerts';
import { useAlertWebSocket } from '../hooks/use-websocket';
import type { Alert, AlertStatus } from '../types';
import type { ColumnsType } from 'antd/es/table';

const levelColor: Record<string, string> = { P0: 'red', P1: 'orange', P2: 'blue' };
const levelLabel: Record<string, string> = { P0: '紧急', P1: '警告', P2: '提示' };
const statusColor: Record<string, string> = {
  active: 'error',
  acknowledged: 'processing',
  recovered: 'success',
};
const statusLabel: Record<string, string> = {
  active: '活跃',
  acknowledged: '已确认',
  recovered: '已恢复',
};

const rulesMap: Record<string, string> = {
  'R-OXY-LOW': '溶氧过低',
  'R-TEMP-HIGH': '水温过高',
  'R-TEMP-LOW': '水温过低',
  'R-AMM-HIGH': '氨氮超标',
  'R-DATA-STALE': '数据中断',
};

const metricLabel: Record<string, string> = {
  dissolved_oxygen: '溶氧 (mg/L)',
  temperature: '水温 (°C)',
  ammonia_nitrogen: '氨氮 (mg/L)',
  '': '—',
};

export default function Alerts() {
  const [poolId, setPoolId] = useState<string | undefined>();
  const [statusFilter, setStatusFilter] = useState<string | undefined>();
  const [levelFilter, setLevelFilter] = useState<string | undefined>();
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);

  const { data, isLoading, refetch } = useAlerts({
    pool_id: poolId,
    status: statusFilter,
    level: levelFilter,
    page,
    size: pageSize,
  });

  const ackMut = useAcknowledgeAlert();
  const recoverMut = useRecoverAlert();
  const [ackBy, setAckBy] = useState('admin');

  useAlertWebSocket(() => {
    refetch();
  });

  const handleAck = async (alertId: string) => {
    try {
      await ackMut.mutateAsync({ id: alertId, acked_by: ackBy });
      message.success('已确认告警');
    } catch {
      message.error('确认失败');
    }
  };

  const handleRecover = async (alertId: string) => {
    try {
      await recoverMut.mutateAsync(alertId);
      message.success('已恢复告警');
    } catch {
      message.error('恢复失败');
    }
  };

  const columns: ColumnsType<Alert> = [
    {
      title: '级别',
      dataIndex: 'level',
      width: 80,
      render: (l: string) => <Tag color={levelColor[l]}>{levelLabel[l] || l}</Tag>,
    },
    {
      title: '状态',
      dataIndex: 'status',
      width: 100,
      render: (s: AlertStatus) => (
        <Badge
          status={statusColor[s] as 'error' | 'processing' | 'success'}
          text={statusLabel[s]}
        />
      ),
    },
    {
      title: '养殖池',
      dataIndex: 'pool_name',
      width: 120,
      render: (name: string | null) => name || '—',
    },
    {
      title: '规则',
      dataIndex: 'rule_code',
      width: 120,
      render: (code: string) => rulesMap[code] || code,
    },
    {
      title: '指标',
      dataIndex: 'metric',
      width: 120,
      render: (m: string) => metricLabel[m] || m,
    },
    {
      title: '触发值',
      key: 'trigger',
      width: 150,
      render: (_: unknown, r: Alert) => {
        if (r.trigger_value == null)
          return (
            <Typography.Text type="secondary">
              {r.status === 'active' ? '数据中断' : '—'}
            </Typography.Text>
          );
        const op =
          r.rule_code === 'R-DATA-STALE'
            ? '> '
            : r.threshold != null
              ? `${r.trigger_value > (r.threshold || 0) ? '>' : '<'} `
              : '';
        return (
          <span>
            <Typography.Text strong>{r.trigger_value}</Typography.Text>
            {r.threshold != null && (
              <Typography.Text type="secondary">
                {' '}
                / 阈值 {op}
                {r.threshold}
              </Typography.Text>
            )}
          </span>
        );
      },
    },
    {
      title: '触发时间',
      dataIndex: 'triggered_at',
      width: 170,
      render: (t: string | null) => (t ? dayjs(t).format('MM-DD HH:mm:ss') : '—'),
    },
    {
      title: '操作',
      key: 'actions',
      width: 200,
      render: (_: unknown, r: Alert) => (
        <Space size="small">
          {r.status === 'active' && (
            <Popconfirm
              title="确认此告警？"
              description={
                <Input
                  size="small"
                  placeholder="确认人"
                  value={ackBy}
                  onChange={(e) => setAckBy(e.target.value)}
                  style={{ marginTop: 8 }}
                />
              }
              onConfirm={() => handleAck(r.id)}
              okText="确认"
              cancelText="取消"
            >
              <Button size="small" icon={<CheckCircle size={14} />} loading={ackMut.isPending}>
                确认
              </Button>
            </Popconfirm>
          )}
          {(r.status === 'active' || r.status === 'acknowledged') && (
            <Button
              size="small"
              icon={<RotateCcw size={14} />}
              danger
              onClick={() => handleRecover(r.id)}
              loading={recoverMut.isPending}
            >
              恢复
            </Button>
          )}
        </Space>
      ),
    },
  ];

  return (
    <Space orientation="vertical" size="large" style={{ width: '100%' }}>
      <div>
        <Typography.Text type="secondary">运维</Typography.Text>
        <Typography.Title level={3} style={{ margin: 0 }}>
          <Bell size={20} style={{ marginRight: 8, verticalAlign: 'middle' }} />
          告警管理
        </Typography.Title>
      </div>

      <SectionCard>
        <Space orientation="vertical" style={{ width: '100%' }} size="middle">
          <Row gutter={[12, 12]} align="middle">
            <Col>
              <Typography.Text type="secondary">筛选：</Typography.Text>
            </Col>
            <Col>
              <Input
                placeholder="池 ID"
                value={poolId}
                onChange={(e) => {
                  setPoolId(e.target.value || undefined);
                  setPage(1);
                }}
                allowClear
                style={{ width: 280 }}
              />
            </Col>
            <Col>
              <Select
                placeholder="状态"
                value={statusFilter}
                onChange={(v) => {
                  setStatusFilter(v);
                  setPage(1);
                }}
                allowClear
                style={{ width: 120 }}
                options={[
                  { value: 'active', label: '活跃' },
                  { value: 'acknowledged', label: '已确认' },
                  { value: 'recovered', label: '已恢复' },
                ]}
              />
            </Col>
            <Col>
              <Select
                placeholder="级别"
                value={levelFilter}
                onChange={(v) => {
                  setLevelFilter(v);
                  setPage(1);
                }}
                allowClear
                style={{ width: 100 }}
                options={[
                  { value: 'P0', label: 'P0 紧急' },
                  { value: 'P1', label: 'P1 警告' },
                  { value: 'P2', label: 'P2 提示' },
                ]}
              />
            </Col>
            <Col>
              <Button onClick={() => refetch()}>刷新</Button>
            </Col>
          </Row>

          <DataTable
            columns={columns}
            data={data?.data || []}
            loading={isLoading}
            rowKey="id"
            emptyText="暂无告警记录"
          />
        </Space>
      </SectionCard>
    </Space>
  );
}
