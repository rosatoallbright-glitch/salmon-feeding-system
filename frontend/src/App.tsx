import { Result } from 'antd';
import { Navigate, Route, Routes } from 'react-router-dom';

import Layout from './components/Layout';
import ProtectedRoute from './components/ProtectedRoute';
import { AuthProvider } from './hooks/use-auth';
import Dashboard from './pages/Dashboard';
import FeedingCalculator from './pages/FeedingCalculator';
import Login from './pages/Login';

function Placeholder({ title }: { title: string }) {
  return (
    <Result
      status="info"
      title={title}
      subTitle="该功能将在后续里程碑中开发"
    />
  );
}

export default function App() {
  return (
    <AuthProvider>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route element={<ProtectedRoute />}>
          <Route element={<Layout />}>
            <Route path="/dashboard" element={<Dashboard />} />
            <Route path="/pools" element={<Placeholder title="养殖池管理" />} />
            <Route path="/feeding/calculator" element={<FeedingCalculator />} />
            <Route path="/analytics" element={<Placeholder title="数据分析" />} />
            <Route path="/alerts" element={<Placeholder title="告警管理" />} />
            <Route path="/settings" element={<Placeholder title="系统设置" />} />
          </Route>
        </Route>
        <Route path="*" element={<Navigate to="/dashboard" replace />} />
      </Routes>
    </AuthProvider>
  );
}
