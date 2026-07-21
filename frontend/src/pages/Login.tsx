import { Fish, Lock, User as UserIcon } from 'lucide-react';
import { useState, type FormEvent } from 'react';
import { useNavigate } from 'react-router-dom';

import { useAuth } from '../hooks/use-auth';
import { ApiError, NetworkError } from '../types';

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();

  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await login(username, password);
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
    <div className="login-shell">
      <form className="login-card" onSubmit={handleSubmit}>
        <div className="login-brand">
          <span className="login-mark" aria-hidden="true">
            <Fish size={26} strokeWidth={2.2} />
          </span>
          <div>
            <strong>三文鱼智能投喂管理系统</strong>
            <small>请登录以继续</small>
          </div>
        </div>

        <label className="field">
          <UserIcon size={16} />
          <input
            type="text"
            autoComplete="username"
            placeholder="用户名"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            required
            minLength={2}
            maxLength={50}
          />
        </label>

        <label className="field">
          <Lock size={16} />
          <input
            type="password"
            autoComplete="current-password"
            placeholder="密码"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
            minLength={6}
            maxLength={100}
          />
        </label>

        {error && <p className="login-error" role="alert">{error}</p>}

        <button type="submit" className="login-button" disabled={submitting}>
          {submitting ? '登录中…' : '登录'}
        </button>

        <p className="login-hint">开发管理员：admin / admin123</p>
      </form>
    </div>
  );
}