import { Segmented, Typography } from 'antd';
import { useState } from 'react';
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import dayjs from 'dayjs';

import { SectionCard } from './ui';
import { useEnvHistory } from '../hooks/use-environment';
import type { EnvPoint } from '../types';

type RangeHours = 24 | 168;

interface EnvChartProps {
  poolId: string;
  defaultHours?: RangeHours;
  height?: number;
}

export default function EnvChart({ poolId, defaultHours = 24, height = 280 }: EnvChartProps) {
  const [hours, setHours] = useState<RangeHours>(defaultHours);
  const { data: points, isLoading } = useEnvHistory(poolId, hours);

  const label = hours === 24 ? '24h' : '7d';
  const title = `环境趋势（${label}）`;

  const chartData = (points || []).map((p: EnvPoint) => ({
    time: p.time
      ? hours === 24
        ? dayjs(p.time).format('HH:mm')
        : dayjs(p.time).format('MM-DD HH:mm')
      : '',
    temperature: p.temperature,
    dissolved_oxygen: p.dissolved_oxygen,
    ph: p.ph,
    ammonia_nitrogen: p.ammonia_nitrogen,
  }));

  return (
    <SectionCard
      title={title}
      sub="水温 + 溶氧"
      extra={
        <Segmented
          size="small"
          value={hours.toString()}
          onChange={(val) => setHours(Number(val) as RangeHours)}
          options={[
            { value: '24', label: '24h' },
            { value: '168', label: '7d' },
          ]}
        />
      }
    >
      {chartData.length > 0 ? (
        <ResponsiveContainer width="100%" height={height}>
          <LineChart data={chartData} margin={{ top: 10, right: 30, bottom: 0, left: -16 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
            <XAxis
              dataKey="time"
              tick={{ fontSize: 12, fill: '#64748b' }}
              axisLine={false}
              tickLine={false}
              interval="preserveStartEnd"
            />
            <YAxis
              yAxisId="left"
              tick={{ fontSize: 12, fill: '#64748b' }}
              axisLine={false}
              tickLine={false}
              label={{ value: '°C', position: 'insideTopLeft', fontSize: 11, fill: '#f43f5e' }}
            />
            <YAxis
              yAxisId="right"
              orientation="right"
              tick={{ fontSize: 12, fill: '#64748b' }}
              axisLine={false}
              tickLine={false}
              label={{ value: 'mg/L', position: 'insideTopRight', fontSize: 11, fill: '#3b82f6' }}
            />
            <Tooltip />
            <Line
              yAxisId="left"
              type="monotone"
              dataKey="temperature"
              stroke="#f43f5e"
              strokeWidth={2}
              dot={false}
              name="水温(°C)"
            />
            <Line
              yAxisId="right"
              type="monotone"
              dataKey="dissolved_oxygen"
              stroke="#3b82f6"
              strokeWidth={2}
              dot={false}
              name="溶氧(mg/L)"
            />
          </LineChart>
        </ResponsiveContainer>
      ) : (
        <div style={{ textAlign: 'center', padding: height / 3 }}>
          <Typography.Text type="secondary">
            {isLoading ? '加载中...' : '暂无环境数据，请启动模拟器或生成种子数据'}
          </Typography.Text>
        </div>
      )}
    </SectionCard>
  );
}
