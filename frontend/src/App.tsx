import { Result } from 'antd';
import { Navigate, Route, Routes } from 'react-router-dom';

import Layout from './components/Layout';
import ProtectedRoute from './components/ProtectedRoute';
import { AuthProvider } from './hooks/use-auth';
import AlertRules from './pages/AlertRules';
import Alerts from './pages/Alerts';
import Dashboard from './pages/Dashboard';
import FeedingCalculator from './pages/FeedingCalculator';
import FeedingRecords from './pages/FeedingRecords';
import Login from './pages/Login';
import PoolDetail from './pages/PoolDetail';
import PoolList from './pages/PoolList';
import SimulatorConfig from './pages/SimulatorConfig';
import WeChatConfig from './pages/WeChatConfig';

function Placeholder({ title }: { title: string }) {
  return <Result status="info" title={title} subTitle="该功能将在后续里程碑中开发" />;
}

export default function App() {
  return (
    <AuthProvider>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route element={<ProtectedRoute />}>
          <Route element={<Layout />}>
            <Route path="/dashboard" element={<Dashboard />} />
            <Route path="/pools" element={<PoolList />} />
            <Route path="/pools/:id" element={<PoolDetail />} />
            <Route path="/feeding/calculator" element={<FeedingCalculator />} />
            <Route path="/feeding/records" element={<FeedingRecords />} />
            <Route path="/alerts" element={<Alerts />} />
            <Route path="/alert-rules" element={<AlertRules />} />
            <Route path="/settings/simulator" element={<SimulatorConfig />} />
            <Route path="/settings/wechat" element={<WeChatConfig />} />
            <Route path="/analytics" element={<Placeholder title="数据分析" />} />
            <Route path="/settings" element={<Placeholder title="系统设置" />} />
          </Route>
        </Route>
        <Route path="*" element={<Navigate to="/dashboard" replace />} />
      </Routes>
    </AuthProvider>
  );
}
