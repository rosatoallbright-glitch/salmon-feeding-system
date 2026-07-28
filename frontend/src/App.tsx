import { Result, Spin } from 'antd';
import { Suspense, lazy } from 'react';
import { Navigate, Route, Routes } from 'react-router-dom';

import Layout from './components/Layout';
import ProtectedRoute from './components/ProtectedRoute';
import { AuthProvider } from './hooks/use-auth';

const Login = lazy(() => import('./pages/Login'));
const Register = lazy(() => import('./pages/Register'));
const Dashboard = lazy(() => import('./pages/Dashboard'));
const PoolList = lazy(() => import('./pages/PoolList'));
const PoolDetail = lazy(() => import('./pages/PoolDetail'));
const FeedingCalculator = lazy(() => import('./pages/FeedingCalculator'));
const FeedingRecords = lazy(() => import('./pages/FeedingRecords'));
const Alerts = lazy(() => import('./pages/Alerts'));
const AlertRules = lazy(() => import('./pages/AlertRules'));
const SimulatorConfig = lazy(() => import('./pages/SimulatorConfig'));
const WeChatConfig = lazy(() => import('./pages/WeChatConfig'));
const UserManagement = lazy(() => import('./pages/UserManagement'));
const AnalyticsFcr = lazy(() => import('./pages/AnalyticsFcr'));
const AnalyticsGrowth = lazy(() => import('./pages/AnalyticsGrowth'));
const AnalyticsEfficiency = lazy(() => import('./pages/AnalyticsEfficiency'));
const AiQa = lazy(() => import('./pages/AiQa'));
const KnowledgeBase = lazy(() => import('./pages/KnowledgeBase'));
const BatchManagement = lazy(() => import('./pages/BatchManagement'));

function LazyFallback() {
  return (
    <div style={{ display: 'grid', placeItems: 'center', height: 200 }}>
      <Spin />
    </div>
  );
}

function Placeholder({ title }: { title: string }) {
  return <Result status="info" title={title} subTitle="该功能将在后续里程碑中开发" />;
}

export default function App() {
  return (
    <AuthProvider>
      <Suspense fallback={<LazyFallback />}>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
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
              <Route path="/settings/users" element={<UserManagement />} />
              <Route path="/analytics/fcr" element={<AnalyticsFcr />} />
              <Route path="/analytics/growth" element={<AnalyticsGrowth />} />
              <Route path="/analytics/efficiency" element={<AnalyticsEfficiency />} />
              <Route path="/qa" element={<AiQa />} />
              <Route path="/knowledge" element={<KnowledgeBase />} />
              <Route path="/batches" element={<BatchManagement />} />
            </Route>
          </Route>
          <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Routes>
      </Suspense>
    </AuthProvider>
  );
}
