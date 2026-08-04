import { Activity, Bug, Database, Pause, Play, RefreshCw, Zap } from 'lucide-react';
import { Button, Card, Col, Row, Select, Space, Statistic, Tag, Typography, message } from 'antd';
import { useEffect, useState } from 'react';

import { SectionCard } from '../components/ui';
import { usePools } from '../hooks/use-pools';
import { apiClient } from '../lib/api-client';
import type { Pool, SeedResult, SimulatorStatus } from '../types';

const ANOMALY_MODES = [
  { value: 'low_oxygen', label: '低溶氧 (DO=3.2)' },
  { value: 'high_temp', label: '高温 (22°C)' },
  { value: 'high_ammonia', label: '高氨氮 (0.03)' },
];

export default function SimulatorConfig() {
  const [running, setRunning] = useState(false);
  const [loading, setLoading] = useState<string | null>(null);

  const [selectedPool, setSelectedPool] = useState<string | undefined>(undefined);
  const [selectedMode, setSelectedMode] = useState<string>('low_oxygen');

  const { data: pools = [] } = usePools();

  const poolOptions = (pools as Pool[]).map((p) => ({
    value: p.id,
    label: `${p.name} (${p.fish_species ?? '三文鱼'} ${p.current_avg_weight ?? '-'}g)`,
  }));

  const fetchStatus = async () => {
    try {
      const res = await apiClient.get<SimulatorStatus>('/simulator/status');
      setRunning(res.running);
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    fetchStatus();
  }, []);

  const handleStart = async () => {
    setLoading('start');
    try {
      await apiClient.post('/simulator/start', {});
      setRunning(true);
      message.success('模拟器已启动');
    } catch (e: unknown) {
      message.error((e as { message?: string })?.message || '启动失败');
    } finally {
      setLoading(null);
    }
  };

  const handleStop = async () => {
    setLoading('stop');
    try {
      await apiClient.post('/simulator/stop', {});
      setRunning(false);
      message.info('模拟器已停止');
    } catch (e: unknown) {
      message.error((e as { message?: string })?.message || '停止失败');
    } finally {
      setLoading(null);
    }
  };

  const handleSeed = async () => {
    setLoading('seed');
    try {
      const res = await apiClient.post<SeedResult>('/simulator/seed', {});
      if (res.skipped) {
        message.info(res.message || '种子数据已存在，跳过');
      } else {
        message.success(`已生成种子数据（${res.pools_created ?? 3} 池）`);
      }
    } catch (e: unknown) {
      message.error((e as { message?: string })?.message || '种子数据生成失败');
    } finally {
      setLoading(null);
    }
  };

  const handleInject = async () => {
    if (!selectedPool) {
      message.warning('请先选择养殖池');
      return;
    }
    setLoading('inject');
    try {
      await apiClient.post(
        `/simulator/inject?pool_id=${encodeURIComponent(selectedPool)}&mode=${encodeURIComponent(
          selectedMode
        )}`,
        {}
      );
      message.success(`已注入异常：${selectedMode}`);
    } catch (e: unknown) {
      message.error((e as { message?: string })?.message || '注入失败');
    } finally {
      setLoading(null);
    }
  };

  const handleClearInject = async () => {
    if (!selectedPool) {
      message.warning('请先选择养殖池');
      return;
    }
    setLoading('clear');
    try {
      await apiClient.post(
        `/simulator/inject/clear?pool_id=${encodeURIComponent(selectedPool)}`,
        {}
      );
      message.success('异常已清除');
    } catch (e: unknown) {
      message.error((e as { message?: string })?.message || '清除失败');
    } finally {
      setLoading(null);
    }
  };

  return (
    <Space orientation="vertical" size="large" style={{ width: '100%' }}>
      <div>
        <Typography.Text type="secondary">运维</Typography.Text>
        <Typography.Title level={3} style={{ margin: 0 }}>
          模拟器控制
        </Typography.Title>
      </div>

      <Row gutter={[16, 16]}>
        <Col xs={24} md={12}>
          <Card variant="borderless">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <Statistic
                title="模拟器状态"
                value={running ? '运行中' : '已停止'}
                prefix={
                  <Tag color={running ? 'success' : 'default'}>
                    {running ? <Activity size={14} /> : <Pause size={14} />}
                  </Tag>
                }
              />
              <Space>
                {!running ? (
                  <Button
                    type="primary"
                    icon={<Play size={16} />}
                    onClick={handleStart}
                    loading={loading === 'start'}
                  >
                    启动
                  </Button>
                ) : (
                  <Button
                    danger
                    icon={<Pause size={16} />}
                    onClick={handleStop}
                    loading={loading === 'stop'}
                  >
                    停止
                  </Button>
                )}
                <Button icon={<RefreshCw size={16} />} onClick={fetchStatus} />
              </Space>
            </div>
            <Typography.Paragraph type="secondary" style={{ marginTop: 12, marginBottom: 0 }}>
              启动后每 30 秒为所有活跃养殖池生成一条模拟环境数据（温度/溶氧/pH/氨氮）。
            </Typography.Paragraph>
          </Card>
        </Col>

        <Col xs={24} md={12}>
          <Card variant="borderless">
            <Statistic
              title="种子数据"
              value="3 池 × 7 天"
              prefix={<Database size={18} color="#1664ff" />}
            />
            <Typography.Paragraph type="secondary" style={{ marginTop: 12, marginBottom: 12 }}>
              生成 A1(幼鱼30g)、A2(生长期300g)、B1(育肥1200g) 三池的完整历史数据，幂等可重复执行。
            </Typography.Paragraph>
            <Button icon={<Zap size={16} />} onClick={handleSeed} loading={loading === 'seed'}>
              生成种子数据
            </Button>
          </Card>
        </Col>
      </Row>

      <SectionCard title="异常注入（M3 演示用）" sub="覆盖下一条模拟数据，供 M3 告警规则引擎消费">
        <Space orientation="vertical" style={{ width: '100%' }}>
          <Space wrap>
            <Typography.Text>养殖池：</Typography.Text>
            <Select
              value={selectedPool}
              onChange={setSelectedPool}
              style={{ width: 340 }}
              placeholder="选择养殖池"
              showSearch
              optionFilterProp="label"
              options={poolOptions}
              notFoundContent="暂无养殖池，请先生成种子数据"
            />
            <Typography.Text>模式：</Typography.Text>
            <Select
              value={selectedMode}
              onChange={setSelectedMode}
              style={{ width: 200 }}
              options={ANOMALY_MODES}
            />
          </Space>
          <Space>
            <Button
              icon={<Bug size={16} />}
              danger
              onClick={handleInject}
              loading={loading === 'inject'}
            >
              注入异常
            </Button>
            <Button onClick={handleClearInject} loading={loading === 'clear'}>
              清除异常
            </Button>
          </Space>
        </Space>
      </SectionCard>
    </Space>
  );
}
