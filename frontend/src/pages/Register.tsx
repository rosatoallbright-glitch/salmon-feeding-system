import { Button, Form, Input, Typography } from 'antd';
import { Fish } from 'lucide-react';
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';

import { useAuth } from '../hooks/use-auth';
import { apiClient } from '../lib/api-client';
import { ApiError, NetworkError } from '../types';

export default function Register() {
  const navigate = useNavigate();
  const { login } = useAuth();
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(values: {
    username: string;
    password: string;
    display_name: string;
  }) {
    setError(null);
    setSubmitting(true);
    try {
      await apiClient.register(values);
      navigate('/dashboard', { replace: true });
    } catch (cause) {
      if (cause instanceof ApiError) {
        setError(cause.body.detail || '注册失败');
      } else if (cause instanceof NetworkError) {
        setError('网络连接失败，请检查后端服务');
      } else {
        setError('注册失败，请稍后重试');
      }
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div style={{ display: 'flex', minHeight: '100vh' }}>
      <div
        style={{
          flex: '1.1',
          background: 'linear-gradient(135deg, #0b1426 0%, #0f172a 100%)',
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'center',
          padding: '60px 56px',
          position: 'relative',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 48 }}>
          <div
            style={{
              width: 44,
              height: 44,
              borderRadius: 10,
              background: 'linear-gradient(135deg, #1664ff 0%, #0055ff 100%)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
            }}
          >
            <Fish size={24} color="#fff" strokeWidth={2.2} />
          </div>
          <div>
            <Typography.Title level={4} style={{ color: '#fff', margin: 0 }}>
              智鲑投喂
            </Typography.Title>
            <Typography.Text style={{ color: '#64748b', fontSize: 13 }}>
              三文鱼智能养殖管理系统
            </Typography.Text>
          </div>
        </div>

        <Typography.Title level={2} style={{ color: '#e2e8f0', marginBottom: 24 }}>
          欢迎加入
          <br />
          智鲑投喂团队
        </Typography.Title>

        <Typography.Text
          style={{ color: '#94a3b8', fontSize: 14, maxWidth: 400, display: 'block' }}
        >
          填写以下信息即可创建账号。注册后默认为技术员角色，管理员可在系统中调整您的权限。
        </Typography.Text>

        <Typography.Text
          style={{ color: '#475569', fontSize: 12, position: 'absolute', bottom: 32, left: 56 }}
        >
          v0.1.0 · (c) 2026 智鲑团队
        </Typography.Text>
      </div>

      <div
        style={{
          flex: 1,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          padding: 40,
        }}
      >
        <div style={{ width: '100%', maxWidth: 380 }}>
          <Typography.Title level={3} style={{ marginBottom: 4 }}>
            注册新账号
          </Typography.Title>
          <Typography.Text type="secondary" style={{ display: 'block', marginBottom: 32 }}>
            请填写以下信息完成注册
          </Typography.Text>

          <Form layout="vertical" onFinish={handleSubmit} size="large">
            <Form.Item
              label="用户名"
              name="username"
              rules={[
                { required: true, message: '请输入用户名' },
                { min: 2, max: 50 },
              ]}
            >
              <Input placeholder="2-50 个字符" />
            </Form.Item>

            <Form.Item
              label="显示名称"
              name="display_name"
              rules={[
                { required: true, message: '请输入显示名称' },
                { min: 1, max: 100 },
              ]}
            >
              <Input placeholder="如：张三" />
            </Form.Item>

            <Form.Item
              label="密码"
              name="password"
              rules={[
                { required: true, message: '请输入密码' },
                { min: 8, max: 100, message: '密码至少 8 位' },
                {
                  validator: (_, value: string) => {
                    if (value && !/[a-zA-Z]/.test(value)) return Promise.reject('密码必须包含字母');
                    if (value && !/\d/.test(value)) return Promise.reject('密码必须包含数字');
                    return Promise.resolve();
                  },
                },
              ]}
            >
              <Input.Password placeholder="至少 8 位，含字母和数字" />
            </Form.Item>

            {error && (
              <Typography.Paragraph type="danger" style={{ margin: '0 0 16px', fontSize: 13 }}>
                {error}
              </Typography.Paragraph>
            )}

            <Form.Item>
              <Button type="primary" htmlType="submit" block loading={submitting}>
                注册
              </Button>
            </Form.Item>

            <div style={{ textAlign: 'center' }}>
              <Typography.Text
                style={{ fontSize: 13, color: '#1664ff', cursor: 'pointer' }}
                onClick={() => navigate('/login')}
              >
                已有账号？返回登录
              </Typography.Text>
            </div>
          </Form>
        </div>
      </div>
    </div>
  );
}
