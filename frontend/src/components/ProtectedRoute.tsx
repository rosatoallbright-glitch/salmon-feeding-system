import { Navigate, Outlet } from 'react-router-dom';

import { useAuth } from '../hooks/use-auth';

export default function ProtectedRoute() {
  const { isAuthenticated, isLoading } = useAuth();

  if (isLoading) {
    return (
      <div className="login-shell">
        <div className="login-card">
          <p>正在恢复会话…</p>
        </div>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  return <Outlet />;
}