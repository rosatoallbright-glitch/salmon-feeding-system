import { Card, Col, DatePicker, Row, Select, Statistic, Tag, Typography } from 'antd';
import { useState } from 'react';
import dayjs from 'dayjs';

import { useFcr, useFcrTrend } from '../hooks/use-analytics';
import { usePools } from '../hooks/use-pools';
import type { Pool } from '../types';
import { SectionCard } from '../components/ui';

const fcrLabelColor: Record<string, string> = {
  优秀: '#10b981',
  良好: '#3b82f6',
  一般: '#f59e0b',
  较差: '#ef4444',
};

export default function AnalyticsFcr() {
  const { data: pools } = usePools();
  const [poolId, setPoolId] = useState<string>();
  const [dates, setDates] = useState<[dayjs.Dayjs, dayjs.Dayjs]>([
    dayjs().subtract(30, 'day'),
    dayjs(),
  ]);

  const start = dates[0]?.format('YYYY-MM-DD') ?? '';
  const end = dates[1]?.format('YYYY-MM-DD') ?? '';

  const { data: fcr, isLoading } = useFcr({
    pool_id: poolId ?? '',
    start_date: start,
    end_date: end,
  });

  const { data: trend } = useFcrTrend(poolId ?? '');

  return (
    <div>
      <Typography.Title level={4}>FCR 饲料转化率分析</Typography.Title>
      <Row gutter={16} style={{ marginBottom: 16 }}>
        <Col>
          <Select
            placeholder="选择养殖池"
            style={{ width: 200 }}
            value={poolId}
            onChange={setPoolId}
            options={(pools ?? []).map((p: Pool) => ({ value: p.id, label: p.name }))}
          />
        </Col>
        <Col>
          <DatePicker.RangePicker
            value={dates}
            onChange={(v) => v && v[0] && v[1] && setDates([v[0], v[1]])}
          />
        </Col>
      </Row>

      {fcr && (
        <Row gutter={24} style={{ marginBottom: 24 }}>
          <Col span={6}>
            <Card>
              <Statistic title="bFCR" value={fcr.bfcr} precision={3} />
              <Tag color={fcrLabelColor[fcr.fcr_label] || '#8b8b8b'}>{fcr.fcr_label}</Tag>
            </Card>
          </Col>
          <Col span={6}>
            <Card>
              <Statistic title="eFCR" value={fcr.efcr} precision={3} />
            </Card>
          </Col>
          <Col span={6}>
            <Card>
              <Statistic title="总投喂量" value={fcr.total_feed_kg} suffix="kg" precision={1} />
            </Card>
          </Col>
          <Col span={6}>
            <Card>
              <Statistic title="日投喂量" value={fcr.daily_feed_kg} suffix="kg/日" precision={2} />
            </Card>
          </Col>
        </Row>
      )}

      <SectionCard title="增重明细">
        <Row gutter={16}>
          <Col span={8}>
            <Statistic
              title="期初生物量"
              value={fcr?.initial_biomass_kg ?? 0}
              suffix="kg"
              precision={1}
            />
          </Col>
          <Col span={8}>
            <Statistic
              title="期末生物量"
              value={fcr?.final_biomass_kg ?? 0}
              suffix="kg"
              precision={1}
            />
          </Col>
          <Col span={8}>
            <Statistic title="增重" value={fcr?.biomass_gain_kg ?? 0} suffix="kg" precision={1} />
          </Col>
        </Row>
      </SectionCard>

      {trend && trend.points.length > 0 && (
        <SectionCard title="FCR 周趋势" style={{ marginTop: 24 }}>
          <Typography.Text type="secondary">{trend.points.length} 周数据</Typography.Text>
        </SectionCard>
      )}
    </div>
  );
}
