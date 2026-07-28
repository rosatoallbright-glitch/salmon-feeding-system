import { Button, Form, Input, Typography } from 'antd';
import { Fish } from 'lucide-react';
import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';

import { useAuth } from '../hooks/use-auth';
import { ApiError, NetworkError } from '../types';

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(values: { username: string; password: string }) {
    setError(null);
    setSubmitting(true);
    try {
      await login(values.username, values.password);
      navigate('/dashboard', { replace: true });
    } catch (cause) {
      if (cause instanceof ApiError && cause.status === 401) {
        setError('用户名或密码错误');
      } else if (cause instanceof NetworkError) {
        setError('网络连接失败，请检查后端服务');
      } else {
        setError('登录失败，请稍后重试');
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
          数据驱动的
          <br />
          精细化投喂
        </Typography.Title>

        <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
          {[
            '基于 Azevedo + FAO 模型的智能投喂计算',
            '水温、溶氧、pH 多维度实时看板',
            '偏差预警与企业微信推送（即将上线）',
          ].map((text) => (
            <div key={text} style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
              <div
                style={{
                  width: 20,
                  height: 20,
                  borderRadius: '50%',
                  background: 'rgba(22, 100, 255, 0.15)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  flexShrink: 0,
                }}
              >
                <span style={{ color: '#1664ff', fontSize: 12 }}>✓</span>
              </div>
              <Typography.Text style={{ color: '#94a3b8', fontSize: 14 }}>{text}</Typography.Text>
            </div>
          ))}
        </div>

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
            欢迎回来
          </Typography.Title>
          <Typography.Text type="secondary" style={{ display: 'block', marginBottom: 32 }}>
            请使用您的账号登录系统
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
              <Input autoComplete="username" placeholder="输入用户名" />
            </Form.Item>

            <Form.Item
              label="密码"
              name="password"
              rules={[
                { required: true, message: '请输入密码' },
                { min: 6, max: 100 },
              ]}
            >
              <Input.Password autoComplete="current-password" placeholder="输入密码" />
            </Form.Item>

            {error && (
              <Typography.Paragraph type="danger" style={{ margin: '0 0 16px', fontSize: 13 }}>
                {error}
              </Typography.Paragraph>
            )}

            <Form.Item>
              <Button type="primary" htmlType="submit" block loading={submitting}>
                登录
              </Button>
            </Form.Item>
          </Form>

          <Typography.Text
            type="secondary"
            style={{ display: 'block', textAlign: 'center', fontSize: 12 }}
          >
            开发管理员：admin / admin123
          </Typography.Text>

          <div style={{ textAlign: 'center', marginTop: 12 }}>
            <Link to="/register">
              <Typography.Text style={{ fontSize: 13, color: '#1664ff' }}>
                注册新账号
              </Typography.Text>
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}
