import { Fish, Thermometer, Waves, Bell, AlertTriangle } from 'lucide-react';
import {
  Button,
  Card,
  Col,
  Row,
  Select,
  Space,
  Spin,
  Statistic,
  Tag,
  Typography,
  List,
  Badge,
} from 'antd';
import { useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Area,
  AreaChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import dayjs from 'dayjs';

import { SectionCard, StatusBadge, doStatus, waterTempStatus } from '../components/ui';
import { usePools } from '../hooks/use-pools';
import { useCurrentEnv, useEnvHistory } from '../hooks/use-environment';
import { useFeedingRecords } from '../hooks/use-feeding';
import { useAlertDashboardSummary } from '../hooks/use-alerts';
import { useAlertWebSocket } from '../hooks/use-websocket';
import { apiClient } from '../lib/api-client';
import type { EnvPoint, FeedingRecord, SimulatorStatus } from '../types';
import { useQuery, useQueryClient } from '@tanstack/react-query';

function PoolEnvCard({
  poolId,
  poolName,
  fishCount,
  avgWeight,
  status,
}: {
  poolId: string;
  poolName: string;
  fishCount: number;
  avgWeight: number;
  status: string;
}) {
  const { data: env } = useCurrentEnv(poolId);
  const navigate = useNavigate();

  const temp = env?.temperature;
  const doVal = env?.dissolved_oxygen;
  const tempSt = temp ? waterTempStatus(temp) : null;
  const doSt = doVal ? doStatus(doVal) : null;
  const overall =
    tempSt === 'danger' || doSt === 'danger'
      ? 'danger'
      : tempSt === 'warn' || doSt === 'warn'
        ? 'warn'
        : 'good';

  const statusLabel =
    { active: '活跃', stocked: '已放养', empty: '空闲', harvested: '已收获' }[status] || status;
  const statusLevel =
    status === 'active'
      ? 'good'
      : status === 'harvested'
        ? 'warn'
        : status === 'stocked'
          ? 'info'
          : 'muted';

  return (
    <Card
      size="small"
      variant="borderless"
      style={{ background: '#f8fafc', cursor: 'pointer' }}
      onClick={() => navigate(`/pools/${poolId}`)}
    >
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'flex-start',
          marginBottom: 12,
        }}
      >
        <div>
          <Typography.Text strong>{poolName}</Typography.Text>
          <div>
            <Typography.Text type="secondary" style={{ fontSize: 12 }}>
              {fishCount.toLocaleString()} 尾 · {avgWeight} g/尾
            </Typography.Text>
          </div>
        </div>
        <StatusBadge
          status={statusLevel as 'good' | 'warn' | 'info' | 'muted'}
          label={statusLabel}
        />
      </div>
      <Row gutter={8}>
        <Col span={8}>
          <Typography.Text type="secondary" style={{ fontSize: 11 }}>
            水温
          </Typography.Text>
          <div>
            <Typography.Text
              strong
              style={{
                color: tempSt === 'good' ? '#2a814b' : tempSt === 'warn' ? '#bd7e00' : '#d7312a',
              }}
            >
              {temp != null ? `${temp}°C` : '—'}
            </Typography.Text>
          </div>
        </Col>
        <Col span={8}>
          <Typography.Text type="secondary" style={{ fontSize: 11 }}>
            溶氧
          </Typography.Text>
          <div>
            <Typography.Text
              strong
              style={{
                color: doSt === 'good' ? '#1664ff' : doSt === 'warn' ? '#bd7e00' : '#d7312a',
              }}
            >
              {doVal != null ? `${doVal} mg/L` : '—'}
            </Typography.Text>
          </div>
        </Col>
        <Col span={8}>
          <Typography.Text type="secondary" style={{ fontSize: 11 }}>
            pH
          </Typography.Text>
          <div>
            <Typography.Text strong>{env?.ph ?? '—'}</Typography.Text>
          </div>
        </Col>
      </Row>
    </Card>
  );
}

export default function Dashboard() {
  const { data: pools, isLoading: poolsLoading } = usePools();
  const navigate = useNavigate();

  const simStatus = useQuery<SimulatorStatus>({
    queryKey: ['simulator', 'status'],
    queryFn: () => apiClient.get<SimulatorStatus>('/simulator/status'),
    refetchInterval: 10_000,
  });

  const activePools = (pools || []).filter((p) => p.status === 'active' || p.status === 'stocked');
  const poolCount = pools?.length ?? 0;

  const firstActiveId = activePools[0]?.id ?? '';
  const [selectedTrendPool, setSelectedTrendPool] = useState<string>(firstActiveId);

  useMemo(() => {
    if (firstActiveId && !selectedTrendPool) {
      setSelectedTrendPool(firstActiveId);
    }
  }, [firstActiveId, selectedTrendPool]);

  const selectedPool = pools?.find((p) => p.id === selectedTrendPool);
  const { data: envHistory, isLoading: historyLoading } = useEnvHistory(
    selectedTrendPool,
    12,
    !!selectedTrendPool
  );

  const tempTrend = (envHistory || []).map((p: EnvPoint) => ({
    time: p.time ? dayjs(p.time).format('HH:mm') : '',
    temp: p.temperature ?? undefined,
  }));

  const todayStr = dayjs().format('YYYY-MM-DD');
  const { data: todayRecords } = useQuery<FeedingRecord[]>({
    queryKey: ['feeding', 'records', '__dashboard__', todayStr],
    queryFn: () =>
      apiClient.get<FeedingRecord[]>(
        `/feeding/records?from=${todayStr}T00:00:00&to=${todayStr}T23:59:59`
      ),
    enabled: activePools.length > 0,
  });

  const todayTotalKg = (todayRecords || []).reduce((sum, r) => sum + r.actual_amount, 0);

  const feedingTrend = (todayRecords || []).slice(0, 20).map((r) => ({
    time: r.record_time ? dayjs(r.record_time).format('HH:mm') : '',
    amount: r.actual_amount,
  }));

  const { data: alertSummary, refetch: refetchAlerts } = useAlertDashboardSummary();
  const qc = useQueryClient();
  useAlertWebSocket(() => {
    refetchAlerts();
    qc.invalidateQueries({ queryKey: ['alerts'] });
  });

  const poolOptions = activePools.map((p) => ({
    value: p.id,
    label: p.name,
  }));

  return (
    <Space orientation="vertical" size="large" style={{ width: '100%' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          <Typography.Text type="secondary">运行概览</Typography.Text>
          <Typography.Title level={3} style={{ margin: 0 }}>
            仪表盘
          </Typography.Title>
        </div>
        <Space>
          <Tag color={simStatus.data?.running ? 'success' : 'default'}>
            {simStatus.data?.running ? '模拟器运行中' : '模拟器已停止'}
          </Tag>
          <Button onClick={() => navigate('/feeding/calculator')}>投喂计算器</Button>
          <Button type="primary" onClick={() => navigate('/pools')}>
            管理养殖池
          </Button>
        </Space>
      </div>

      <Row gutter={[16, 16]}>
        <Col xs={12} md={6}>
          <Card variant="borderless">
            <Statistic
              title="养殖池总数"
              value={poolsLoading ? '—' : poolCount}
              suffix="个"
              prefix={<Waves size={18} color="#1664ff" />}
              loading={poolsLoading}
            />
          </Card>
        </Col>
        <Col xs={12} md={6}>
          <Card variant="borderless">
            <Statistic
              title="活跃池数"
              value={activePools.length}
              suffix="个"
              prefix={<Fish size={18} color="#2a814b" />}
            />
          </Card>
        </Col>
        <Col xs={12} md={6}>
          <Card variant="borderless">
            <Statistic
              title="今日投喂量"
              value={todayTotalKg > 0 ? Math.round(todayTotalKg) : '—'}
              suffix={todayTotalKg > 0 ? 'kg' : ''}
              prefix={<Fish size={18} color="#1664ff" />}
            />
          </Card>
        </Col>
        <Col xs={12} md={6}>
          <Card
            variant="borderless"
            onClick={() => navigate('/alerts')}
            style={{ cursor: 'pointer' }}
          >
            <Statistic
              title="活跃告警"
              value={alertSummary?.total_active ?? (simStatus.data?.running ? '—' : '—')}
              suffix="条"
              prefix={
                alertSummary && alertSummary.total_active > 0 ? (
                  <Badge count={alertSummary.total_active} color="#d7312a">
                    <Bell size={18} color="#d7312a" />
                  </Badge>
                ) : (
                  <Bell size={18} color="#737a87" />
                )
              }
              styles={{
                content: {
                  color: (alertSummary?.total_active ?? 0) > 0 ? '#d7312a' : undefined,
                },
              }}
            />
            {alertSummary && alertSummary.total_active > 0 && (
              <div style={{ marginTop: 8 }}>
                {alertSummary.active_p0 > 0 && (
                  <Tag color="red" style={{ fontSize: 11 }}>
                    P0×{alertSummary.active_p0}
                  </Tag>
                )}
                {alertSummary.active_p1 > 0 && (
                  <Tag color="orange" style={{ fontSize: 11 }}>
                    P1×{alertSummary.active_p1}
                  </Tag>
                )}
                {alertSummary.active_p2 > 0 && (
                  <Tag color="blue" style={{ fontSize: 11 }}>
                    P2×{alertSummary.active_p2}
                  </Tag>
                )}
              </div>
            )}
          </Card>
        </Col>
      </Row>

      <Row gutter={[16, 16]}>
        <Col xs={24} lg={12}>
          <SectionCard
            title="水温趋势"
            sub={selectedPool ? `${selectedPool.name} · 近12小时` : '近 12 小时'}
            extra={
              activePools.length > 1 ? (
                <Select
                  size="small"
                  value={selectedTrendPool}
                  onChange={setSelectedTrendPool}
                  style={{ width: 120 }}
                  options={poolOptions}
                />
              ) : undefined
            }
          >
            {tempTrend.length > 0 ? (
              <ResponsiveContainer width="100%" height={220}>
                <LineChart data={tempTrend} margin={{ top: 10, right: 20, bottom: 0, left: -16 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                  <XAxis
                    dataKey="time"
                    tick={{ fontSize: 12, fill: '#64748b' }}
                    axisLine={false}
                    tickLine={false}
                  />
                  <YAxis
                    tick={{ fontSize: 12, fill: '#64748b' }}
                    axisLine={false}
                    tickLine={false}
                    label={{
                      value: '°C',
                      position: 'insideTopLeft',
                      fontSize: 11,
                      fill: '#64748b',
                    }}
                  />
                  <Tooltip />
                  <Line
                    type="monotone"
                    dataKey="temp"
                    stroke="#f43f5e"
                    strokeWidth={2.5}
                    dot={false}
                    name="水温"
                  />
                </LineChart>
              </ResponsiveContainer>
            ) : (
              <Typography.Text
                type="secondary"
                style={{ display: 'block', textAlign: 'center', padding: 40 }}
              >
                {historyLoading
                  ? '加载中...'
                  : activePools.length === 0
                    ? '暂无可显示趋势的活跃池'
                    : '暂无温度数据，请启动模拟器或生成种子数据'}
              </Typography.Text>
            )}
          </SectionCard>
        </Col>
        <Col xs={24} lg={12}>
          <SectionCard title="今日投喂" sub="实际投喂量 (kg)">
            {feedingTrend.length > 0 ? (
              <ResponsiveContainer width="100%" height={220}>
                <AreaChart
                  data={feedingTrend}
                  margin={{ top: 10, right: 20, bottom: 0, left: -16 }}
                >
                  <defs>
                    <linearGradient id="feedGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor="#2a814b" stopOpacity={0.3} />
                      <stop offset="100%" stopColor="#2a814b" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                  <XAxis
                    dataKey="time"
                    tick={{ fontSize: 12, fill: '#64748b' }}
                    axisLine={false}
                    tickLine={false}
                  />
                  <YAxis
                    tick={{ fontSize: 12, fill: '#64748b' }}
                    axisLine={false}
                    tickLine={false}
                  />
                  <Tooltip />
                  <Area
                    type="monotone"
                    dataKey="amount"
                    stroke="#2a814b"
                    strokeWidth={2.5}
                    fill="url(#feedGrad)"
                  />
                </AreaChart>
              </ResponsiveContainer>
            ) : (
              <Typography.Text
                type="secondary"
                style={{ display: 'block', textAlign: 'center', padding: 40 }}
              >
                暂无今日投喂数据
              </Typography.Text>
            )}
          </SectionCard>
        </Col>
      </Row>

      <SectionCard
        title="养殖池概览"
        sub="点击查看详情"
        extra={
          <Button type="link" size="small" onClick={() => navigate('/pools')}>
            查看全部
          </Button>
        }
      >
        {poolsLoading ? (
          <div style={{ textAlign: 'center', padding: 40 }}>
            <Spin />
          </div>
        ) : (pools || []).length === 0 ? (
          <Typography.Text
            type="secondary"
            style={{ display: 'block', textAlign: 'center', padding: 40 }}
          >
            暂无养殖池，请先生成种子数据或创建养殖池
          </Typography.Text>
        ) : (
          <Row gutter={[12, 12]} style={{ padding: '8px 4px' }}>
            {(pools || []).map((pool) => (
              <Col key={pool.id} xs={24} sm={12} lg={8}>
                <PoolEnvCard
                  poolId={pool.id}
                  poolName={pool.name}
                  fishCount={pool.stocking_count}
                  avgWeight={pool.current_avg_weight}
                  status={pool.status}
                />
              </Col>
            ))}
          </Row>
        )}
      </SectionCard>

      {alertSummary && alertSummary.recent_alerts.length > 0 && (
        <SectionCard
          title="最近告警"
          sub={
            alertSummary.total_active > 0 ? `共 ${alertSummary.total_active} 条活跃告警` : undefined
          }
          extra={
            <Button type="link" size="small" onClick={() => navigate('/alerts')}>
              查看全部
            </Button>
          }
        >
          <List
            size="small"
            dataSource={alertSummary.recent_alerts}
            renderItem={(a) => (
              <List.Item style={{ cursor: 'pointer' }} onClick={() => navigate('/alerts')}>
                <List.Item.Meta
                  avatar={
                    <Tag color={a.level === 'P0' ? 'red' : a.level === 'P1' ? 'orange' : 'blue'}>
                      {a.level}
                    </Tag>
                  }
                  title={
                    <span>
                      {a.pool_name || '—'} · {a.rule_code}
                    </span>
                  }
                  description={a.triggered_at ? dayjs(a.triggered_at).format('MM-DD HH:mm') : '—'}
                />
                <Tag
                  color={
                    a.status === 'active'
                      ? 'error'
                      : a.status === 'acknowledged'
                        ? 'processing'
                        : 'success'
                  }
                >
                  {a.status === 'active'
                    ? '活跃'
                    : a.status === 'acknowledged'
                      ? '已确认'
                      : '已恢复'}
                </Tag>
              </List.Item>
            )}
          />
        </SectionCard>
      )}
    </Space>
  );
}
