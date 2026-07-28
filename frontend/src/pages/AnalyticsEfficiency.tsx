import { Col, Row, Select, Statistic, Typography } from 'antd';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
} from 'recharts';
import { useState } from 'react';

import { useEfficiency } from '../hooks/use-analytics';
import { usePools } from '../hooks/use-pools';
import type { Pool } from '../types';
import { SectionCard } from '../components/ui';

const PIE_COLORS = ['#10b981', '#0ea5e9', '#f59e0b', '#ef4444'];

export default function AnalyticsEfficiency() {
  const { data: pools } = usePools();
  const [poolId, setPoolId] = useState<string>();
  const { data: eff, isLoading } = useEfficiency(poolId ?? '');

  return (
    <div>
      <Typography.Title level={4}>投喂效率分析</Typography.Title>
      <Select
        placeholder="选择养殖池"
        style={{ width: 200, marginBottom: 16 }}
        value={poolId}
        onChange={setPoolId}
        options={(pools ?? []).map((p: Pool) => ({ value: p.id, label: p.name }))}
      />

      {eff && (
        <>
          <Row gutter={16} style={{ marginBottom: 24 }}>
            <Col span={8}>
              <Statistic title="异常投喂率" value={eff.abnormal_rate} suffix="%" precision={1} />
            </Col>
            <Col span={8}>
              <Statistic title="平均偏差率" value={eff.deviation_avg} suffix="%" precision={1} />
            </Col>
          </Row>

          {eff.trend.length > 0 && (
            <SectionCard title="偏差率趋势">
              <ResponsiveContainer width="100%" height={280}>
                <LineChart data={eff.trend}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="date" />
                  <YAxis />
                  <Tooltip />
                  <Line
                    type="monotone"
                    dataKey="deviation_pct"
                    stroke="#f59e0b"
                    name="偏差率(%)"
                    strokeWidth={2}
                  />
                </LineChart>
              </ResponsiveContainer>
            </SectionCard>
          )}
        </>
      )}
    </div>
  );
}
