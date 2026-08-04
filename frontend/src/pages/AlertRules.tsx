import {
  Button,
  Input,
  InputNumber,
  Modal,
  Select,
  Space,
  Switch,
  Tag,
  Typography,
  message,
} from 'antd';
import { Shield, Plus } from 'lucide-react';
import { useState } from 'react';

import { DataTable, SectionCard } from '../components/ui';
import {
  useAlertRules,
  useCreateAlertRule,
  useToggleAlertRule,
  useUpdateAlertRule,
} from '../hooks/use-alert-rules';
import type { AlertRule, AlertLevel } from '../types';
import type { ColumnsType } from 'antd/es/table';

const levelColor: Record<string, string> = { P0: 'red', P1: 'orange', P2: 'blue' };
const metricOptions = [
  { value: 'temperature', label: '水温' },
  { value: 'dissolved_oxygen', label: '溶氧' },
  { value: 'ammonia_nitrogen', label: '氨氮' },
];

export default function AlertRules() {
  const { data: rules, isLoading, refetch } = useAlertRules();
  const toggleMut = useToggleAlertRule();
  const updateMut = useUpdateAlertRule();
  const createMut = useCreateAlertRule();

  const [editRule, setEditRule] = useState<AlertRule | null>(null);
  const [editThreshold, setEditThreshold] = useState<number>(0);
  const [editLevel, setEditLevel] = useState<AlertLevel>('P1');
  const [editNotify, setEditNotify] = useState(true);

  const [showCreate, setShowCreate] = useState(false);
  const [newCode, setNewCode] = useState('');
  const [newName, setNewName] = useState('');
  const [newMetric, setNewMetric] = useState<string>('temperature');
  const [newOp, setNewOp] = useState('>');
  const [newThreshold, setNewThreshold] = useState(0);
  const [newLevel, setNewLevel] = useState<AlertLevel>('P1');
  const [togglingId, setTogglingId] = useState<string | null>(null);

  const handleToggle = async (rule: AlertRule) => {
    setTogglingId(rule.id);
    try {
      await toggleMut.mutateAsync({ id: rule.id, enabled: !rule.enabled });
      message.success(rule.enabled ? '已禁用' : '已启用');
    } catch {
      message.error('操作失败');
    } finally {
      setTogglingId(null);
    }
  };

  const openEdit = (rule: AlertRule) => {
    setEditRule(rule);
    setEditThreshold(rule.threshold);
    setEditLevel(rule.level);
    setEditNotify(rule.notify_wechat);
  };

  const handleSave = async () => {
    if (!editRule) return;
    try {
      await updateMut.mutateAsync({
        id: editRule.id,
        threshold: editThreshold,
        level: editLevel,
        notify_wechat: editNotify,
      });
      message.success('规则已更新');
      setEditRule(null);
    } catch {
      message.error('更新失败');
    }
  };

  const handleCreate = async () => {
    if (!newCode || !newName) {
      message.warning('代码和名称不能为空');
      return;
    }
    try {
      await createMut.mutateAsync({
        code: newCode,
        name: newName,
        metric: newMetric,
        operator: newOp,
        threshold: newThreshold,
        level: newLevel,
        enabled: true,
        notify_wechat: true,
      });
      message.success('规则已创建');
      setShowCreate(false);
      setNewCode('');
      setNewName('');
      setNewThreshold(0);
    } catch {
      message.error('创建失败');
    }
  };

  const columns: ColumnsType<AlertRule> = [
    {
      title: '代码',
      dataIndex: 'code',
      width: 140,
    },
    {
      title: '名称',
      dataIndex: 'name',
      width: 120,
    },
    {
      title: '监测指标',
      dataIndex: 'metric',
      width: 120,
      render: (m: string | null) =>
        m ? (
          metricOptions.find((o) => o.value === m)?.label || m
        ) : (
          <Typography.Text type="secondary">数据中断</Typography.Text>
        ),
    },
    {
      title: '条件',
      key: 'condition',
      width: 150,
      render: (_: unknown, r: AlertRule) => {
        if (r.code === 'R-DATA-STALE')
          return <Typography.Text type="secondary">无新数据 &gt;{r.threshold}min</Typography.Text>;
        const opLabel: Record<string, string> = {
          '>': '&gt;',
          '<': '&lt;',
          '>=': '&ge;',
          '<=': '&le;',
        };
        return (
          <span>
            {opLabel[r.operator || ''] || r.operator}{' '}
            <Typography.Text strong>{r.threshold}</Typography.Text>
          </span>
        );
      },
    },
    {
      title: '级别',
      dataIndex: 'level',
      width: 80,
      render: (l: string) => <Tag color={levelColor[l]}>{l}</Tag>,
    },
    {
      title: '企微通知',
      dataIndex: 'notify_wechat',
      width: 90,
      render: (v: boolean) => <Tag color={v ? 'green' : 'default'}>{v ? '开启' : '关闭'}</Tag>,
    },
    {
      title: '状态',
      dataIndex: 'enabled',
      width: 80,
      render: (v: boolean, r: AlertRule) => (
        <Switch
          key={r.id}
          checked={v}
          size="small"
          loading={togglingId === r.id}
          onChange={() => handleToggle(r)}
        />
      ),
    },
    {
      title: '操作',
      key: 'actions',
      width: 80,
      render: (_: unknown, r: AlertRule) => (
        <Button size="small" onClick={() => openEdit(r)}>
          编辑
        </Button>
      ),
    },
  ];

  return (
    <Space orientation="vertical" size="large" style={{ width: '100%' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <div>
          <Typography.Text type="secondary">运维</Typography.Text>
          <Typography.Title level={3} style={{ margin: 0 }}>
            <Shield size={20} style={{ marginRight: 8, verticalAlign: 'middle' }} />
            告警规则
          </Typography.Title>
        </div>
        <Button type="primary" icon={<Plus size={16} />} onClick={() => setShowCreate(true)}>
          新建规则
        </Button>
      </div>

      <SectionCard>
        <DataTable
          columns={columns}
          data={rules || []}
          loading={isLoading}
          rowKey="id"
          emptyText="暂无规则"
        />
      </SectionCard>

      <Modal
        title={`编辑规则：${editRule?.code}`}
        open={!!editRule}
        onOk={handleSave}
        onCancel={() => setEditRule(null)}
        confirmLoading={updateMut.isPending}
      >
        <Space orientation="vertical" style={{ width: '100%' }}>
          <div>
            <Typography.Text type="secondary">阈值</Typography.Text>
            <InputNumber
              style={{ width: '100%' }}
              value={editThreshold}
              onChange={(v) => setEditThreshold(v ?? 0)}
              step={0.1}
            />
          </div>
          <div>
            <Typography.Text type="secondary">级别</Typography.Text>
            <Select
              style={{ width: '100%' }}
              value={editLevel}
              onChange={setEditLevel}
              options={[
                { value: 'P0', label: 'P0 紧急' },
                { value: 'P1', label: 'P1 警告' },
                { value: 'P2', label: 'P2 提示' },
              ]}
            />
          </div>
          <div>
            <Typography.Text type="secondary">企微通知</Typography.Text>
            <Switch checked={editNotify} onChange={setEditNotify} />
          </div>
        </Space>
      </Modal>

      <Modal
        title="新建告警规则"
        open={showCreate}
        onOk={handleCreate}
        onCancel={() => setShowCreate(false)}
        confirmLoading={createMut.isPending}
      >
        <Space orientation="vertical" style={{ width: '100%' }}>
          <Input
            placeholder="代码（如 R-PH-LOW）"
            value={newCode}
            onChange={(e) => setNewCode(e.target.value)}
          />
          <Input
            placeholder="名称（如 pH过低）"
            value={newName}
            onChange={(e) => setNewName(e.target.value)}
          />
          <Select
            style={{ width: '100%' }}
            value={newMetric}
            onChange={setNewMetric}
            options={metricOptions}
            placeholder="监测指标"
          />
          <Select
            style={{ width: '100%' }}
            value={newOp}
            onChange={setNewOp}
            options={[
              { value: '>', label: '> 大于' },
              { value: '<', label: '< 小于' },
              { value: '>=', label: '≥ 大于等于' },
              { value: '<=', label: '≤ 小于等于' },
            ]}
          />
          <div>
            <Typography.Text type="secondary">阈值</Typography.Text>
            <InputNumber
              style={{ width: '100%' }}
              value={newThreshold}
              onChange={(v) => setNewThreshold(v ?? 0)}
              step={0.1}
            />
          </div>
          <Select
            style={{ width: '100%' }}
            value={newLevel}
            onChange={setNewLevel}
            options={[
              { value: 'P0', label: 'P0 紧急' },
              { value: 'P1', label: 'P1 警告' },
              { value: 'P2', label: 'P2 提示' },
            ]}
            placeholder="告警级别"
          />
        </Space>
      </Modal>
    </Space>
  );
}
