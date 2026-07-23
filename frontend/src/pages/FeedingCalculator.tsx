import { AlertTriangle, Calculator, CheckCircle2, Fish, Info } from 'lucide-react';
import { Alert, Button, Card, Col, Divider, InputNumber, Row, Select, Space, Statistic, Tag, Typography } from 'antd';
import { useMemo, useState } from 'react';

import { SectionCard } from '../components/ui';
import { waterTempStatus } from '../components/ui';

function feedingRate(temp: number, weight: number): number {
  let base: number;
  if (weight < 100) base = 3.0;
  else if (weight < 300) base = 2.0;
  else if (weight < 500) base = 1.5;
  else if (weight < 1000) base = 1.2;
  else base = 0.8;

  let factor: number;
  if (temp < 8) factor = 0.3;
  else if (temp < 10) factor = 0.6;
  else if (temp < 12) factor = 0.8;
  else if (temp < 14) factor = 1.0;
  else if (temp < 16) factor = 1.1;
  else if (temp < 18) factor = 0.8;
  else factor = 0.4;

  return Math.round(base * factor * 100) / 100;
}

export default function FeedingCalculator() {
  const [poolId, setPoolId] = useState('A1');
  const [waterTemp, setWaterTemp] = useState(14.2);
  const [fishCount, setFishCount] = useState(12000);
  const [avgWeight, setAvgWeight] = useState(320);
  const [feedType, setFeedType] = useState('standard');

  const result = useMemo(() => {
    const rate = feedingRate(waterTemp, avgWeight);
    const totalBiomass = fishCount * avgWeight;
    const dailyAmount = Math.round(((totalBiomass * rate) / 100) * 10) / 10;
    const tempSt = waterTempStatus(waterTemp);
    return { rate, totalBiomass: totalBiomass / 1000, dailyAmount, tempSt };
  }, [waterTemp, fishCount, avgWeight]);

  const deviation = result.dailyAmount > 0 ? ((result.dailyAmount - 350) / 350) * 100 : 0;
  const devLevel: 'good' | 'warn' | 'danger' =
    Math.abs(deviation) <= 5 ? 'good' : Math.abs(deviation) <= 15 ? 'warn' : 'danger';

  const feedFreq = result.tempSt === 'good' ? 4 : result.tempSt === 'warn' ? 3 : 2;

  return (
    <Space direction="vertical" size="large" style={{ width: '100%' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          <Typography.Text type="secondary">智能投喂</Typography.Text>
          <Typography.Title level={3} style={{ margin: 0 }}>
            投喂计算器
          </Typography.Title>
        </div>
        <Tag color="processing">Azevedo 模型</Tag>
      </div>

      <Row gutter={[16, 16]}>
        <Col xs={24} lg={10}>
          <SectionCard title="投喂参数" sub="输入当前养殖环境数据">
            <Space direction="vertical" size="middle" style={{ width: '100%', padding: '8px 0' }}>
              <div>
                <Typography.Text style={{ display: 'block', marginBottom: 6 }}>
                  养殖池
                </Typography.Text>
                <Select
                  value={poolId}
                  onChange={setPoolId}
                  style={{ width: '100%' }}
                  options={[
                    { value: 'A1', label: 'A1 号池 (12,000 尾)' },
                    { value: 'A2', label: 'A2 号池 (11,500 尾)' },
                    { value: 'B1', label: 'B1 号池 (10,000 尾)' },
                    { value: 'B2', label: 'B2 号池 (9,800 尾)' },
                    { value: 'C1', label: 'C1 号池 (8,500 尾)' },
                    { value: 'C2', label: 'C2 号池 (7,600 尾)' },
                  ]}
                />
              </div>
              <div>
                <Typography.Text style={{ display: 'block', marginBottom: 6 }}>
                  水温（°C）
                </Typography.Text>
                <InputNumber
                  value={waterTemp}
                  onChange={(v) => setWaterTemp(v ?? 0)}
                  step={0.1}
                  style={{ width: '100%' }}
                  placeholder="12-16°C 最佳"
                />
              </div>
              <div>
                <Typography.Text style={{ display: 'block', marginBottom: 6 }}>
                  养殖尾数
                </Typography.Text>
                <InputNumber
                  value={fishCount}
                  onChange={(v) => setFishCount(v ?? 0)}
                  step={100}
                  style={{ width: '100%' }}
                  placeholder="当前池内鱼尾数"
                />
              </div>
              <div>
                <Typography.Text style={{ display: 'block', marginBottom: 6 }}>
                  平均体重（g/尾）
                </Typography.Text>
                <InputNumber
                  value={avgWeight}
                  onChange={(v) => setAvgWeight(v ?? 0)}
                  step={1}
                  style={{ width: '100%' }}
                  placeholder="单尾平均体重"
                />
              </div>
              <div>
                <Typography.Text style={{ display: 'block', marginBottom: 6 }}>
                  饲料类型
                </Typography.Text>
                <Select
                  value={feedType}
                  onChange={setFeedType}
                  style={{ width: '100%' }}
                  options={[
                    { value: 'standard', label: '标准颗粒饲料' },
                    { value: 'high-protein', label: '高蛋白饲料 (+8%)' },
                    { value: 'extruded', label: '膨化饲料' },
                    { value: 'custom', label: '自定义' },
                  ]}
                />
              </div>
              {result.tempSt !== 'good' && (
                <Alert
                  type={result.tempSt === 'danger' ? 'error' : 'warning'}
                  showIcon
                  icon={result.tempSt === 'danger' ? <AlertTriangle size={16} /> : <Info size={16} />}
                  message={
                    result.tempSt === 'danger'
                      ? `水温 ${waterTemp}°C 超出安全范围，建议暂停投喂并检查水温调控设备`
                      : `水温 ${waterTemp}°C 接近临界值，建议适当减少投喂量`
                  }
                />
              )}
            </Space>
          </SectionCard>
        </Col>

        <Col xs={24} lg={14}>
          <Space direction="vertical" size="middle" style={{ width: '100%' }}>
            <Card variant="borderless" style={{ background: '#f8fafc' }}>
              <Statistic
                title="今日建议投喂量"
                value={result.dailyAmount}
                suffix="kg / 天"
                valueStyle={{ fontSize: 36, fontWeight: 600, color: '#1664ff' }}
              />
            </Card>

            <Card variant="borderless">
              <Row gutter={[16, 16]}>
                <Col span={12}>
                  <Statistic title="日投喂率" value={result.rate} suffix="%" />
                </Col>
                <Col span={12}>
                  <Statistic title="总生物量" value={Math.round(result.totalBiomass)} suffix="kg" />
                </Col>
                <Col span={12}>
                  <Statistic title="建议分餐次数" value={feedFreq} suffix="次" />
                </Col>
                <Col span={12}>
                  <Statistic
                    title="单次投喂量"
                    value={(result.dailyAmount / feedFreq).toFixed(1)}
                    suffix="kg"
                  />
                </Col>
              </Row>
              <Divider style={{ margin: '16px 0' }} />
              <Space>
                <Typography.Text type="secondary">水温状态：</Typography.Text>
                <Tag color={result.tempSt === 'good' ? 'success' : result.tempSt === 'warn' ? 'warning' : 'error'}>
                  {result.tempSt === 'good' ? '最佳范围' : result.tempSt === 'warn' ? '需关注' : '异常'}
                </Tag>
              </Space>
            </Card>

            {result.dailyAmount > 0 && (
              <Alert
                type={devLevel === 'good' ? 'success' : devLevel === 'warn' ? 'warning' : 'error'}
                showIcon
                icon={devLevel === 'good' ? <CheckCircle2 size={16} /> : <AlertTriangle size={16} />}
                message={`与历史均值(350 kg)偏差 ${deviation > 0 ? '+' : ''}${deviation.toFixed(1)}%${
                  devLevel === 'good'
                    ? '，投喂量正常'
                    : devLevel === 'warn'
                      ? '，建议关注投喂偏差'
                      : '，偏差较大，请核查环境参数'
                }`}
              />
            )}

            <Space style={{ width: '100%' }}>
              <Button type="primary" size="large" block icon={<Calculator size={18} />}>
                生成投喂计划
              </Button>
              <Button size="large" icon={<Fish size={18} />}>
                记录投喂
              </Button>
            </Space>

            <Alert
              type="info"
              showIcon
              icon={<Info size={16} />}
              message="计算基于 Azevedo (2004) 模型，综合考虑水温与鱼体体重对摄食率的影响。实际投喂量需结合鱼群活跃度、溶氧等实时数据调整。"
            />
          </Space>
        </Col>
      </Row>
    </Space>
  );
}
