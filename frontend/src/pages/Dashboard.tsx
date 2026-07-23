import {
  AlertTriangle,
  ArrowDownRight,
  ArrowUpRight,
  Bell,
  Droplets,
  Fish,
  Minus,
  Thermometer,
  Waves,
} from 'lucide-react';
import {
  Alert,
  Button,
  Card,
  Col,
  List,
  Progress,
  Row,
  Space,
  Statistic,
  Tag,
  Typography,
} from 'antd';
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

import { SectionCard, StatusBadge } from '../components/ui';
import { doStatus, statusLabel, waterTempStatus } from '../components/ui';

const tempTrend = [
  { time: '00:00', temp: 13.2 },
  { time: '04:00', temp: 12.8 },
  { time: '08:00', temp: 13.5 },
  { time: '12:00', temp: 14.8 },
  { time: '14:00', temp: 15.2 },
  { time: '16:00', temp: 14.6 },
  { time: '20:00', temp: 13.9 },
  { time: '23:00', temp: 13.4 },
];

const feedingTrend = [
  { day: '周一', amount: 320 },
  { day: '周二', amount: 340 },
  { day: '周三', amount: 310 },
  { day: '周四', amount: 365 },
  { day: '周五', amount: 380 },
  { day: '周六', amount: 350 },
  { day: '今日', amount: 372 },
];

interface PoolData {
  id: string;
  name: string;
  temp: number;
  do: number;
  ph: number;
  fishCount: number;
  avgWeight: number;
  feedingRate: number;
  lastFed: string;
}

const pools: PoolData[] = [
  { id: 'A1', name: 'A1 号池', temp: 14.2, do: 8.1, ph: 7.4, fishCount: 12000, avgWeight: 320, feedingRate: 92, lastFed: '10 分钟前' },
  { id: 'A2', name: 'A2 号池', temp: 13.8, do: 7.6, ph: 7.2, fishCount: 11500, avgWeight: 315, feedingRate: 88, lastFed: '25 分钟前' },
  { id: 'B1', name: 'B1 号池', temp: 15.1, do: 6.8, ph: 7.6, fishCount: 10000, avgWeight: 340, feedingRate: 95, lastFed: '5 分钟前' },
  { id: 'B2', name: 'B2 号池', temp: 12.5, do: 5.2, ph: 7.0, fishCount: 9800, avgWeight: 305, feedingRate: 76, lastFed: '1 小时前' },
  { id: 'C1', name: 'C1 号池', temp: 14.6, do: 7.9, ph: 7.5, fishCount: 8500, avgWeight: 350, feedingRate: 90, lastFed: '15 分钟前' },
  { id: 'C2', name: 'C2 号池', temp: 17.2, do: 4.8, ph: 7.8, fishCount: 7600, avgWeight: 330, feedingRate: 68, lastFed: '2 小时前' },
];

const alerts = [
  { level: 'danger' as const, icon: <AlertTriangle size={16} />, title: 'C2 号池水温异常', desc: '当前水温 17.2°C，超出安全范围 (>16°C)', time: '12 分钟前' },
  { level: 'warn' as const, icon: <Droplets size={16} />, title: 'B2 号池溶氧偏低', desc: '当前 DO 5.2 mg/L，低于 6 mg/L 阈值', time: '28 分钟前' },
  { level: 'warn' as const, icon: <Bell size={16} />, title: 'B2 号池投喂率偏低', desc: '投喂率 76%，建议检查鱼群活跃度', time: '1 小时前' },
  { level: 'good' as const, icon: <Fish size={16} />, title: 'A1 号池投喂完成', desc: '本次投喂 96 kg，偏差 +3%', time: '10 分钟前' },
];

const alertColorMap: Record<string, 'error' | 'warning' | 'success'> = {
  danger: 'error',
  warn: 'warning',
  good: 'success',
};

export default function Dashboard() {
  return (
    <Space direction="vertical" size="large" style={{ width: '100%' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          <Typography.Text type="secondary">运行概览</Typography.Text>
          <Typography.Title level={3} style={{ margin: 0 }}>
            仪表盘
          </Typography.Title>
        </div>
        <Space>
          <Button>今日</Button>
          <Button>本周</Button>
          <Button type="primary">投喂计算器</Button>
        </Space>
      </div>

      <Row gutter={[16, 16]}>
        <Col xs={12} md={6}>
          <Card variant="borderless">
            <Statistic
              title="养殖池总数"
              value={6}
              suffix="个"
              prefix={<Waves size={18} color="#1664ff" />}
            />
            <Typography.Text type="secondary" style={{ fontSize: 12 }}>
              4 正常 / 2 需关注
            </Typography.Text>
          </Card>
        </Col>
        <Col xs={12} md={6}>
          <Card variant="borderless">
            <Statistic
              title="平均水温"
              value={14.6}
              suffix="°C"
              prefix={<Thermometer size={18} color="#2a814b" />}
              valueStyle={{ color: '#2a814b' }}
            />
            <Typography.Text type="secondary" style={{ fontSize: 12 }}>
              <ArrowDownRight size={12} /> 较昨日 -0.3°C
            </Typography.Text>
          </Card>
        </Col>
        <Col xs={12} md={6}>
          <Card variant="borderless">
            <Statistic
              title="今日投喂量"
              value={372}
              suffix="kg"
              prefix={<Fish size={18} color="#1664ff" />}
              valueStyle={{ color: '#1664ff' }}
            />
            <Typography.Text type="secondary" style={{ fontSize: 12 }}>
              <ArrowUpRight size={12} /> 较昨日 +6.3%
            </Typography.Text>
          </Card>
        </Col>
        <Col xs={12} md={6}>
          <Card variant="borderless">
            <Statistic
              title="活跃告警"
              value={2}
              suffix="条"
              prefix={<AlertTriangle size={18} color="#bd7e00" />}
              valueStyle={{ color: '#bd7e00' }}
            />
            <Typography.Text type="secondary" style={{ fontSize: 12 }}>
              <Minus size={12} /> 需处理
            </Typography.Text>
          </Card>
        </Col>
      </Row>

      <Row gutter={[16, 16]}>
        <Col xs={24} lg={12}>
          <SectionCard
            title="水温趋势"
            sub="近 24 小时"
            extra={<StatusBadge status="good" />}
          >
            <ResponsiveContainer width="100%" height={220}>
              <LineChart data={tempTrend} margin={{ top: 10, right: 20, bottom: 0, left: -16 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                <XAxis dataKey="time" tick={{ fontSize: 12, fill: '#64748b' }} axisLine={false} tickLine={false} />
                <YAxis domain={[12, 16]} tick={{ fontSize: 12, fill: '#64748b' }} axisLine={false} tickLine={false} />
                <Tooltip />
                <Line type="monotone" dataKey="temp" stroke="#1664ff" strokeWidth={2.5} dot={{ r: 3, fill: '#1664ff' }} activeDot={{ r: 5 }} />
              </LineChart>
            </ResponsiveContainer>
          </SectionCard>
        </Col>
        <Col xs={24} lg={12}>
          <SectionCard title="投喂量趋势" sub="近 7 天 (kg)" extra={<Tag>本周</Tag>}>
            <ResponsiveContainer width="100%" height={220}>
              <AreaChart data={feedingTrend} margin={{ top: 10, right: 20, bottom: 0, left: -16 }}>
                <defs>
                  <linearGradient id="feedGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#1664ff" stopOpacity={0.3} />
                    <stop offset="100%" stopColor="#1664ff" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                <XAxis dataKey="day" tick={{ fontSize: 12, fill: '#64748b' }} axisLine={false} tickLine={false} />
                <YAxis tick={{ fontSize: 12, fill: '#64748b' }} axisLine={false} tickLine={false} />
                <Tooltip />
                <Area type="monotone" dataKey="amount" stroke="#1664ff" strokeWidth={2.5} fill="url(#feedGrad)" />
              </AreaChart>
            </ResponsiveContainer>
          </SectionCard>
        </Col>
      </Row>

      <Row gutter={[16, 16]}>
        <Col xs={24} lg={16}>
          <SectionCard
            title="养殖池概览"
            sub="点击查看详情"
            extra={<Button type="link" size="small">查看全部</Button>}
          >
            <Row gutter={[12, 12]} style={{ padding: '8px 4px' }}>
              {pools.map((pool) => {
                const tempSt = waterTempStatus(pool.temp);
                const doSt = doStatus(pool.do);
                const overall =
                  tempSt === 'danger' || doSt === 'danger'
                    ? 'danger'
                    : tempSt === 'warn' || doSt === 'warn'
                      ? 'warn'
                      : 'good';
                const progressColor =
                  overall === 'good' ? '#2a814b' : overall === 'warn' ? '#bd7e00' : '#d7312a';

                return (
                  <Col key={pool.id} xs={24} sm={12} lg={8}>
                    <Card size="small" variant="borderless" style={{ background: '#f8fafc' }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 12 }}>
                        <div>
                          <Typography.Text strong>{pool.name}</Typography.Text>
                          <div>
                            <Typography.Text type="secondary" style={{ fontSize: 12 }}>
                              {pool.fishCount.toLocaleString()} 尾 · {pool.avgWeight} g/尾
                            </Typography.Text>
                          </div>
                        </div>
                        <StatusBadge status={overall} label={statusLabel(overall)} />
                      </div>
                      <Row gutter={8}>
                        <Col span={8}>
                          <Typography.Text type="secondary" style={{ fontSize: 11 }}>水温</Typography.Text>
                          <div>
                            <Typography.Text
                              strong
                              style={{ color: tempSt === 'good' ? '#2a814b' : tempSt === 'warn' ? '#bd7e00' : '#d7312a' }}
                            >
                              {pool.temp}°C
                            </Typography.Text>
                          </div>
                        </Col>
                        <Col span={8}>
                          <Typography.Text type="secondary" style={{ fontSize: 11 }}>溶氧</Typography.Text>
                          <div>
                            <Typography.Text
                              strong
                              style={{ color: doSt === 'good' ? '#2a814b' : doSt === 'warn' ? '#bd7e00' : '#d7312a' }}
                            >
                              {pool.do} mg/L
                            </Typography.Text>
                          </div>
                        </Col>
                        <Col span={8}>
                          <Typography.Text type="secondary" style={{ fontSize: 11 }}>pH</Typography.Text>
                          <div>
                            <Typography.Text strong>{pool.ph}</Typography.Text>
                          </div>
                        </Col>
                      </Row>
                      <Progress
                        percent={pool.feedingRate}
                        size="small"
                        strokeColor={progressColor}
                        style={{ marginTop: 10, marginBottom: 4 }}
                      />
                      <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                        <Typography.Text type="secondary" style={{ fontSize: 11 }}>
                          投喂率 {pool.feedingRate}%
                        </Typography.Text>
                        <Typography.Text type="secondary" style={{ fontSize: 11 }}>
                          {pool.lastFed}
                        </Typography.Text>
                      </div>
                    </Card>
                  </Col>
                );
              })}
            </Row>
          </SectionCard>
        </Col>
        <Col xs={24} lg={8}>
          <SectionCard title="告警与通知" sub="实时更新" extra={<Button type="link" size="small">全部</Button>}>
            <List
              dataSource={alerts}
              renderItem={(item) => (
                <List.Item style={{ alignItems: 'flex-start', padding: '10px 0' }}>
                  <div style={{ display: 'flex', gap: 10, width: '100%' }}>
                    <Tag color={alertColorMap[item.level]} style={{ marginTop: 2 }}>
                      {item.icon}
                    </Tag>
                    <div style={{ flex: 1 }}>
                      <Typography.Text strong style={{ display: 'block', fontSize: 13 }}>
                        {item.title}
                      </Typography.Text>
                      <Typography.Text type="secondary" style={{ fontSize: 12 }}>
                        {item.desc}
                      </Typography.Text>
                      <div>
                        <Typography.Text type="secondary" style={{ fontSize: 11 }}>
                          {item.time}
                        </Typography.Text>
                      </div>
                    </div>
                  </div>
                </List.Item>
              )}
            />
          </SectionCard>
        </Col>
      </Row>
    </Space>
  );
}
