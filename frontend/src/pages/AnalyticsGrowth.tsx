import { Col, Row, Select, Statistic, Tag, Typography } from 'antd';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from 'recharts';
import { useState } from 'react';

import { useGrowth } from '../hooks/use-analytics';
import { usePools } from '../hooks/use-pools';
import type { Pool } from '../types';
import { SectionCard } from '../components/ui';

const sgrColor: Record<string, string> = {
  快速生长: '#10b981',
  正常生长: '#3b82f6',
  缓慢生长: '#f59e0b',
  生长停滞: '#ef4444',
};

export default function AnalyticsGrowth() {
  const { data: pools } = usePools();
  const [poolId, setPoolId] = useState<string>();
  const { data: growth, isLoading } = useGrowth(poolId ?? '');

  const chartData = (growth?.points ?? []).map((p) => ({
    ...p,
    day: `D${p.day_of_culture}`,
  }));

  return (
    <div>
      <Typography.Title level={4}>生长曲线分析</Typography.Title>
      <Select
        placeholder="选择养殖池"
        style={{ width: 200, marginBottom: 16 }}
        value={poolId}
        onChange={setPoolId}
        options={(pools ?? []).map((p: Pool) => ({ value: p.id, label: p.name }))}
      />

      {growth && (
        <Row gutter={16} style={{ marginBottom: 16 }}>
          <Col span={6}>
            <Statistic title="SGR" value={growth.sgr} suffix="% / 天" precision={2} />
          </Col>
          <Col span={6}>
            <Tag color={sgrColor[growth.label] || '#8b8b8b'}>{growth.label}</Tag>
          </Col>
        </Row>
      )}

      <SectionCard title="体重 vs 养殖天数">
        {chartData.length > 0 ? (
          <ResponsiveContainer width="100%" height={320}>
            <LineChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="day" />
              <YAxis label={{ value: '体重(g)', position: 'insideLeft', angle: -90 }} />
              <Tooltip />
              <Line
                type="monotone"
                dataKey="avg_weight"
                stroke="#0ea5e9"
                name="实测体重(g)"
                strokeWidth={2}
              />
            </LineChart>
          </ResponsiveContainer>
        ) : (
          <Typography.Text type="secondary">暂无称重记录</Typography.Text>
        )}
      </SectionCard>
    </div>
  );
}
