/**
 * 智鲑投喂 · 通用 UI 组件库（基于 Ant Design 封装）
 */
import { Card, Empty, Statistic, Table, Tag, Typography } from 'antd';
import type { ColumnsType } from 'antd/es/table';
import type { ReactNode } from 'react';

export type { ColumnsType };

/* —— StatCard 统计卡片 —— */
export function StatCard({
  title,
  value,
  unit,
  prefix,
  valueStyle,
}: {
  title: string;
  value: string | number;
  unit?: string;
  prefix?: ReactNode;
  valueStyle?: React.CSSProperties;
}) {
  return (
    <Card variant="borderless" style={{ height: '100%' }}>
      <Statistic
        title={title}
        value={value}
        prefix={prefix}
        suffix={unit}
        styles={{ content: { fontSize: 28, fontWeight: 600, ...valueStyle } }}
      />
    </Card>
  );
}

/* —— StatusBadge 状态标签 —— */
const statusColorMap: Record<string, string> = {
  good: 'success',
  warn: 'warning',
  danger: 'error',
  info: 'processing',
  muted: 'default',
};

const statusTextMap: Record<string, string> = {
  good: '正常',
  warn: '注意',
  danger: '异常',
  info: '信息',
  muted: '已停用',
};

export function StatusBadge({
  status,
  label,
}: {
  status: 'good' | 'warn' | 'danger' | 'info' | 'muted';
  label?: string;
}) {
  return <Tag color={statusColorMap[status]}>{label ?? statusTextMap[status]}</Tag>;
}

/* —— SectionCard 卡片容器 —— */
export function SectionCard({
  title,
  sub,
  extra,
  children,
  style,
}: {
  title?: string;
  sub?: string;
  extra?: ReactNode;
  children: ReactNode;
  style?: React.CSSProperties;
}) {
  return (
    <Card
      title={
        title ? (
          <div>
            <Typography.Text strong>{title}</Typography.Text>
            {sub && (
              <Typography.Text type="secondary" style={{ fontSize: 12, marginLeft: 8 }}>
                {sub}
              </Typography.Text>
            )}
          </div>
        ) : undefined
      }
      extra={extra}
      style={{ height: '100%', ...style }}
    >
      {children}
    </Card>
  );
}

/* —— DataTable 通用表格 —— */
export function DataTable<T>({
  columns,
  data,
  loading,
  rowKey = 'id',
  emptyText = '暂无数据',
}: {
  columns: ColumnsType<T>;
  data: T[];
  loading?: boolean;
  rowKey?: string;
  emptyText?: string;
}) {
  return (
    <Table
      columns={columns}
      dataSource={data}
      rowKey={rowKey}
      loading={loading}
      scroll={{ x: 'max-content' }}
      pagination={{ pageSize: 10, showSizeChanger: true, showTotal: (t) => `共 ${t} 条` }}
      locale={{ emptyText: <Empty description={emptyText} /> }}
      size="middle"
    />
  );
}

/* —— EmptyState 空状态 —— */
export function EmptyState({ title, description }: { title: string; description?: string }) {
  return (
    <Empty description={title}>
      {description && <Typography.Text type="secondary">{description}</Typography.Text>}
    </Empty>
  );
}

/* —— 辅助：状态→中文 —— */
export function statusLabel(status: 'good' | 'warn' | 'danger') {
  return { good: '正常', warn: '注意', danger: '异常' }[status];
}

/* —— 辅助：水温状态判定 —— */
export function waterTempStatus(temp: number): 'good' | 'warn' | 'danger' {
  if (temp >= 12 && temp <= 16) return 'good';
  if (temp >= 8 && temp < 12) return 'warn';
  if (temp > 16 && temp <= 18) return 'warn';
  return 'danger';
}

/* —— 辅助：溶氧状态判定 —— */
export function doStatus(doValue: number): 'good' | 'warn' | 'danger' {
  if (doValue >= 7) return 'good';
  if (doValue >= 5) return 'warn';
  return 'danger';
}
