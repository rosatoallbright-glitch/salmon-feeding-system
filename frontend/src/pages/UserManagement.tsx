import { Tag, Table, Card, Typography, Button, Popconfirm, Select, message } from 'antd';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { apiClient } from '../lib/api-client';
import type { UserManage } from '../types';

const ROLE_LABELS: Record<string, string> = {
  admin: '管理员',
  manager: '场长',
  technician: '技术员',
};

export default function UserManagement() {
  const queryClient = useQueryClient();

  const { data: users, isLoading } = useQuery({
    queryKey: ['users'],
    queryFn: () => apiClient.getUsers(),
  });

  const updateRoleMutation = useMutation({
    mutationFn: ({ id, role }: { id: string; role: string }) => apiClient.updateUserRole(id, role),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['users'] });
      message.success('角色已更新');
    },
    onError: () => message.error('更新角色失败'),
  });

  const toggleActiveMutation = useMutation({
    mutationFn: ({ id, is_active }: { id: string; is_active: boolean }) =>
      apiClient.updateUserActive(id, is_active),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['users'] });
      message.success('状态已更新');
    },
    onError: () => message.error('更新状态失败'),
  });

  const columns = [
    {
      title: '用户名',
      dataIndex: 'username',
      key: 'username',
    },
    {
      title: '显示名称',
      dataIndex: 'display_name',
      key: 'display_name',
    },
    {
      title: '角色',
      dataIndex: 'role',
      key: 'role',
      render: (role: string, record: UserManage) => (
        <Select
          value={role}
          size="small"
          style={{ width: 110 }}
          onChange={(val) => updateRoleMutation.mutate({ id: record.id, role: val })}
          options={[
            { value: 'admin', label: '管理员' },
            { value: 'manager', label: '场长' },
            { value: 'technician', label: '技术员' },
          ]}
        />
      ),
    },
    {
      title: '状态',
      dataIndex: 'is_active',
      key: 'is_active',
      render: (active: boolean) =>
        active ? <Tag color="green">启用</Tag> : <Tag color="red">禁用</Tag>,
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      key: 'created_at',
      render: (v: string) => (v ? new Date(v).toLocaleString('zh-CN') : '-'),
    },
    {
      title: '操作',
      key: 'action',
      render: (_: unknown, record: UserManage) => (
        <Popconfirm
          title={record.is_active ? '确认禁用该账号？' : '确认启用该账号？'}
          onConfirm={() =>
            toggleActiveMutation.mutate({ id: record.id, is_active: !record.is_active })
          }
        >
          <Button size="small" type="link" danger={record.is_active}>
            {record.is_active ? '禁用' : '启用'}
          </Button>
        </Popconfirm>
      ),
    },
  ];

  return (
    <div>
      <Typography.Title level={4}>用户管理</Typography.Title>
      <Card>
        <Typography.Paragraph type="secondary">
          <strong>角色说明：</strong>
          <Tag color="red">管理员</Tag>拥有全部权限（用户管理、规则配置、模拟器、企微）；
          <Tag color="orange">场长</Tag>可配置告警规则、操作模拟器、配置企微，但不可管理用户；
          <Tag color="blue">技术员</Tag>仅可查看养殖数据、告警及分析看板，不可修改系统配置。
        </Typography.Paragraph>
      </Card>
      <Card title="用户列表" style={{ marginTop: 16 }}>
        <Table
          dataSource={users}
          columns={columns}
          rowKey="id"
          loading={isLoading}
          pagination={{ pageSize: 20, showSizeChanger: false }}
        />
      </Card>
    </div>
  );
}
