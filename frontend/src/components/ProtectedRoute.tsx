import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { Result } from 'antd';
import { ShieldAlert } from 'lucide-react';

import { useAuth } from '../hooks/use-auth';
import type { UserRole } from '../types';

interface ProtectedRouteProps {
  /** 允许访问的角色；不传则仅校验已登录 */
  roles?: UserRole[];
}

export default function ProtectedRoute({ roles }: ProtectedRouteProps) {
  const { isAuthenticated, isLoading, user } = useAuth();
  const location = useLocation();

  if (isLoading) {
    return (
      <div
        style={{
          display: 'grid',
          placeItems: 'center',
          minHeight: '100vh',
          background: 'var(--ink-50)',
        }}
      >
        <div style={{ color: 'var(--ink-500)', fontSize: '14px' }}>正在恢复会话...</div>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  if (roles && user && !roles.includes(user.role)) {
    return (
      <div style={{ display: 'grid', placeItems: 'center', minHeight: '60vh' }}>
        <Result
          status="403"
          icon={<ShieldAlert size={48} />}
          title="权限不足"
          subTitle={`当前角色无权访问「${location.pathname}」页面，请联系管理员。`}
        />
      </div>
    );
  }

  return <Outlet />;
}
