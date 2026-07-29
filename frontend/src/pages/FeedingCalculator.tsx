import {
  AlertTriangle,
  Calculator,
  CheckCircle2,
  Droplets,
  Fish,
  Info,
  Thermometer,
} from 'lucide-react';
import {
  Alert,
  Button,
  Card,
  Col,
  Divider,
  InputNumber,
  Row,
  Select,
  Space,
  Statistic,
  Tag,
  Typography,
  message,
} from 'antd';
import { useState } from 'react';

import { SectionCard, waterTempStatus } from '../components/ui';
import { usePools } from '../hooks/use-pools';
import { useCreateFeedingRecord, useFeedingCalculate } from '../hooks/use-feeding';
import type { FeedingInput } from '../types';

export default function FeedingCalculator() {
  const { data: pools } = usePools();
  const calculate = useFeedingCalculate();
  const createRecord = useCreateFeedingRecord();

  const [poolId, setPoolId] = useState<string | undefined>(undefined);
  const [waterTemp, setWaterTemp] = useState(14.0);
  const [fishCount, setFishCount] = useState(10000);
  const [avgWeight, setAvgWeight] = useState(500);
  const [dissolvedOxygen, setDissolvedOxygen] = useState<number | undefined>(7.5);
  const [actualAmount, setActualAmount] = useState<number | undefined>(undefined);

  const selectedPool = pools?.find((p) => p.id === poolId);

  const handlePoolChange = (id: string) => {
    setPoolId(id);
    const pool = pools?.find((p) => p.id === id);
    if (pool) {
      setFishCount(pool.stocking_count);
      setAvgWeight(pool.current_avg_weight);
    }
  };

  const handleCalculate = () => {
    if (!waterTemp || !fishCount || !avgWeight) {
      message.warning('请填写完整参数');
      return;
    }
    const input: FeedingInput = {
      water_temp: waterTemp,
      body_weight: avgWeight,
      fish_count: fishCount,
    };
    if (dissolvedOxygen) input.dissolved_oxygen = dissolvedOxygen;
    calculate.mutate(input);
  };

  const result = calculate.data;
  const tempSt = waterTempStatus(waterTemp);

  const handleRecord = async () => {
    if (!result || !poolId) {
      message.warning('请先选择养殖池并计算投喂量');
      return;
    }
    const act = actualAmount ?? result.daily_amount_kg;
    await createRecord.mutateAsync({
      pool_id: poolId,
      temperature: waterTemp,
      avg_body_weight: avgWeight,
      fish_count: fishCount,
      suggested_amount: result.daily_amount_kg,
      actual_amount: act,
      note: result.env_label !== '最优投喂条件' ? result.env_label : undefined,
    });
    message.success('投喂记录已保存');
  };

  const poolOptions = (pools || []).map((p) => ({
    value: p.id,
    label: `${p.name} (${p.stocking_count.toLocaleString()} 尾 / ${p.current_avg_weight}g)`,
  }));

  return (
    <Space orientation="vertical" size="large" style={{ width: '100%' }}>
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
            <Space orientation="vertical" size="middle" style={{ width: '100%', padding: '8px 0' }}>
              <div>
                <Typography.Text style={{ display: 'block', marginBottom: 6 }}>
                  养殖池
                </Typography.Text>
                <Select
                  value={poolId}
                  onChange={handlePoolChange}
                  style={{ width: '100%' }}
                  placeholder="选择养殖池（自动填入数据）"
                  options={poolOptions}
                  showSearch
                  optionFilterProp="label"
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
                  prefix={<Thermometer size={14} color="#737a87" />}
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
                  prefix={<Fish size={14} color="#737a87" />}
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
                />
              </div>
              <div>
                <Typography.Text style={{ display: 'block', marginBottom: 6 }}>
                  溶氧（mg/L，选填）
                </Typography.Text>
                <InputNumber
                  value={dissolvedOxygen}
                  onChange={(v) => setDissolvedOxygen(v ?? undefined)}
                  step={0.1}
                  style={{ width: '100%' }}
                  placeholder="留空则使用 Azevedo 基础模型"
                  prefix={<Droplets size={14} color="#737a87" />}
                />
              </div>
              <Button
                type="primary"
                block
                icon={<Calculator size={16} />}
                onClick={handleCalculate}
                loading={calculate.isPending}
              >
                计算投喂量
              </Button>
            </Space>
          </SectionCard>
        </Col>

        <Col xs={24} lg={14}>
          <Space orientation="vertical" size="middle" style={{ width: '100%' }}>
            {!result && !calculate.isPending && (
              <Card variant="borderless" style={{ textAlign: 'center', padding: 48 }}>
                <Calculator size={40} color="#cbd5e1" />
                <Typography.Paragraph type="secondary" style={{ marginTop: 12 }}>
                  输入参数后点击"计算投喂量"
                </Typography.Paragraph>
              </Card>
            )}

            {result && (
              <>
                <Card variant="borderless" style={{ background: '#f3f7ff' }}>
                  <Statistic
                    title="今日建议投喂量"
                    value={Math.round(result.daily_amount_kg * 100) / 100}
                    suffix="kg / 天"
                    styles={{ content: { fontSize: 36, fontWeight: 600, color: '#1664ff' } }}
                  />
                </Card>

                <Card variant="borderless">
                  <Row gutter={[16, 16]}>
                    <Col span={8}>
                      <Statistic
                        title="日投喂率"
                        value={Math.round(result.feed_rate_pct * 100) / 100}
                        suffix="%"
                      />
                    </Col>
                    <Col span={8}>
                      <Statistic
                        title="单尾日摄食"
                        value={Math.round(result.feed_intake_per_fish * 100) / 100}
                        suffix="g"
                      />
                    </Col>
                    <Col span={8}>
                      <Statistic
                        title="总生物量"
                        value={Math.round((avgWeight * fishCount) / 1000)}
                        suffix="kg"
                      />
                    </Col>
                    <Col span={8}>
                      <Statistic title="建议分餐" value={result.frequency_per_day} suffix="次" />
                    </Col>
                    <Col span={8}>
                      <Statistic
                        title="单次投喂量"
                        value={
                          Math.round(
                            (result.daily_amount_kg / Math.max(result.frequency_per_day, 1)) * 100
                          ) / 100
                        }
                        suffix="kg"
                      />
                    </Col>
                    <Col span={8}>
                      <Statistic title="粒径" value={result.pellet_size_mm} />
                    </Col>
                  </Row>

                  <Divider style={{ margin: '16px 0' }} />

                  <Space wrap>
                    <Typography.Text type="secondary">模型：</Typography.Text>
                    <Tag>{result.model_used}</Tag>
                    <Typography.Text type="secondary">状态：</Typography.Text>
                    <Tag
                      color={
                        result.env_label.includes('最优')
                          ? 'success'
                          : result.env_label.includes('暂停')
                            ? 'error'
                            : 'warning'
                      }
                    >
                      {result.env_label}
                    </Tag>
                    <Typography.Text type="secondary">水温：</Typography.Text>
                    <Tag
                      color={
                        tempSt === 'good' ? 'success' : tempSt === 'warn' ? 'warning' : 'error'
                      }
                    >
                      {tempSt === 'good' ? '最佳范围' : tempSt === 'warn' ? '需关注' : '异常'}
                    </Tag>
                  </Space>
                </Card>

                {result.env_label !== '最优投喂条件' && (
                  <Alert
                    type={result.env_label.includes('暂停') ? 'error' : 'warning'}
                    showIcon
                    icon={
                      result.env_label.includes('暂停') ? (
                        <AlertTriangle size={16} />
                      ) : (
                        <Info size={16} />
                      )
                    }
                    message={result.env_label}
                  />
                )}

                <Card variant="borderless" title="记录投喂">
                  <Space orientation="vertical" size="middle" style={{ width: '100%' }}>
                    <InputNumber
                      value={actualAmount ?? result.daily_amount_kg}
                      onChange={(v) => setActualAmount(v ?? undefined)}
                      step={0.1}
                      style={{ width: '100%' }}
                      addonBefore="实际投喂量 (kg)"
                      placeholder="默认使用建议量"
                    />
                    {actualAmount != null && actualAmount !== result.daily_amount_kg && (
                      <Alert
                        type={
                          Math.abs(
                            ((actualAmount - result.daily_amount_kg) / result.daily_amount_kg) * 100
                          ) > 15
                            ? 'error'
                            : 'warning'
                        }
                        showIcon
                        icon={<CheckCircle2 size={16} />}
                        message={`偏差：${Math.round(
                          ((actualAmount - result.daily_amount_kg) / result.daily_amount_kg) * 100
                        )}%${
                          Math.abs(
                            ((actualAmount - result.daily_amount_kg) / result.daily_amount_kg) * 100
                          ) > 15
                            ? '，异常标注'
                            : ''
                        }`}
                      />
                    )}
                    <Button
                      type="primary"
                      block
                      icon={<Fish size={16} />}
                      onClick={handleRecord}
                      loading={createRecord.isPending}
                      disabled={!poolId}
                    >
                      记录投喂
                    </Button>
                  </Space>
                </Card>
              </>
            )}

            <Alert
              type="info"
              showIcon
              icon={<Info size={16} />}
              message="基于 Azevedo (2004) 模型，综合考虑水温与鱼体体重对摄食率影响。含溶氧时启用 Hill 修正。实际投喂量需结合鱼群活跃度等实时数据调整。"
            />
          </Space>
        </Col>
      </Row>
    </Space>
  );
}
