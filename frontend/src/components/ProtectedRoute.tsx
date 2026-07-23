import { Navigate, Outlet } from 'react-router-dom';

import { useAuth } from '../hooks/use-auth';

export default function ProtectedRoute() {
  const { isAuthenticated, isLoading } = useAuth();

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

  return <Outlet />;
}
