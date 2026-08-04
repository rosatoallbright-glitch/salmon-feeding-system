import {
  Bell,
  BookOpen,
  ClipboardList,
  Fish,
  LayoutDashboard,
  LogOut,
  Menu as MenuIcon,
  MessageSquare,
  Settings,
  Shield,
  TrendingUp,
  UserCog,
  Waves,
} from 'lucide-react';
import { Avatar, Badge, Button, Drawer, Layout as AntLayout, Menu, Typography } from 'antd';
import { useEffect, useState } from 'react';
import { Link, Outlet, useLocation } from 'react-router-dom';

import { useAuth } from '../hooks/use-auth';
import type { UserRole } from '../types';

const { Header, Content } = AntLayout;

interface NavItem {
  key: string;
  label: string;
  icon: React.ReactNode;
  badge?: number;
  /** 允许访问的最低角色等级；admin > manager > technician */
  roles?: UserRole[];
}

/** 所有角色都可见，不设 roles */
const mainNav: NavItem[] = [
  { key: '/dashboard', label: '仪表盘', icon: <LayoutDashboard size={16} /> },
  { key: '/pools', label: '养殖池', icon: <Waves size={16} /> },
  { key: '/feeding/calculator', label: '投喂计算器', icon: <TrendingUp size={16} /> },
  { key: '/feeding/records', label: '投喂记录', icon: <ClipboardList size={16} /> },
];

/** 告警管理全员可见；规则配置/模拟器/企微限 manager+；用户管理限 admin */
const opsNav: NavItem[] = [
  { key: '/alerts', label: '告警管理', icon: <Bell size={16} />, badge: 0 },
  {
    key: '/alert-rules',
    label: '告警规则',
    icon: <Shield size={16} />,
    roles: ['admin', 'manager'],
  },
  {
    key: '/settings/simulator',
    label: '模拟器',
    icon: <Settings size={16} />,
    roles: ['admin', 'manager'],
  },
  {
    key: '/settings/wechat',
    label: '企微配置',
    icon: <MessageSquare size={16} />,
    roles: ['admin', 'manager'],
  },
  { key: '/settings/users', label: '用户管理', icon: <UserCog size={16} />, roles: ['admin'] },
];

const analyticsNav: NavItem[] = [
  { key: '/analytics/fcr', label: 'FCR 分析', icon: <TrendingUp size={16} /> },
  { key: '/analytics/growth', label: '生长曲线', icon: <TrendingUp size={16} /> },
  { key: '/analytics/efficiency', label: '投喂效率', icon: <TrendingUp size={16} /> },
];

const knowledgeNav: NavItem[] = [
  { key: '/qa', label: 'AI 问答', icon: <MessageSquare size={16} /> },
  { key: '/knowledge', label: '知识库', icon: <BookOpen size={16} />, roles: ['admin', 'manager'] },
];

const batchNav: NavItem[] = [
  { key: '/batches', label: '批次管理', icon: <ClipboardList size={16} /> },
];

const ROLE_LABELS: Record<UserRole, string> = {
  admin: '管理员',
  manager: '场长',
  technician: '技术员',
};

function useClock() {
  const [now, setNow] = useState(new Date());
  useEffect(() => {
    const id = setInterval(() => setNow(new Date()), 1000);
    return () => clearInterval(id);
  }, []);
  return now;
}

function useIsMobile() {
  const [isMobile, setIsMobile] = useState(() => window.matchMedia('(max-width: 768px)').matches);
  useEffect(() => {
    const mq = window.matchMedia('(max-width: 768px)');
    const handler = (e: MediaQueryListEvent) => setIsMobile(e.matches);
    mq.addEventListener('change', handler);
    return () => mq.removeEventListener('change', handler);
  }, []);
  return isMobile;
}

export default function Layout() {
  const { user, logout } = useAuth();
  const { pathname } = useLocation();
  const now = useClock();
  const isMobile = useIsMobile();
  const [drawerOpen, setDrawerOpen] = useState(false);

  // 路由切换后自动收起移动端抽屉
  useEffect(() => {
    setDrawerOpen(false);
  }, [pathname]);
  const initial = user?.display_name?.charAt(0) ?? '用';
  const dateStr = now.toLocaleDateString('zh-CN', { month: '2-digit', day: '2-digit' });
  const timeStr = now.toLocaleTimeString('zh-CN', {
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  });

  const filterByRole = (items: NavItem[]) =>
    items.filter((item) => !item.roles || item.roles.includes(user?.role ?? 'technician'));

  const menuItems = [
    {
      type: 'group' as const,
      label: '主功能',
      key: 'main',
      children: filterByRole(mainNav).map((item) => ({
        key: item.key,
        icon: item.icon,
        label: <Link to={item.key}>{item.label}</Link>,
      })),
    },
    {
      type: 'group' as const,
      label: '数据分析',
      key: 'analytics',
      children: filterByRole(analyticsNav).map((item) => ({
        key: item.key,
        icon: item.icon,
        label: <Link to={item.key}>{item.label}</Link>,
      })),
    },
    {
      type: 'group' as const,
      label: '知识问答',
      key: 'knowledge',
      children: filterByRole(knowledgeNav).map((item) => ({
        key: item.key,
        icon: item.icon,
        label: <Link to={item.key}>{item.label}</Link>,
      })),
    },
    {
      type: 'group' as const,
      label: '养殖管理',
      key: 'batches',
      children: filterByRole(batchNav).map((item) => ({
        key: item.key,
        icon: item.icon,
        label: <Link to={item.key}>{item.label}</Link>,
      })),
    },
    {
      type: 'group' as const,
      label: '运维',
      key: 'ops',
      children: filterByRole(opsNav).map((item) => ({
        key: item.key,
        icon: item.icon,
        label: (
          <Link to={item.key}>
            {item.label}
            {item.badge && (
              <Badge count={item.badge} size="small" offset={[8, 0]} color="#d7312a" />
            )}
          </Link>
        ),
      })),
    },
  ];

  const siderContent = (
    <>
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          gap: 10,
          padding: '16px 20px',
          height: 56,
          flexShrink: 0,
          borderBottom: '1px solid #eaedf1',
        }}
      >
        <div
          style={{
            width: 32,
            height: 32,
            borderRadius: 6,
            background: '#1664ff',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
          }}
        >
          <Fish size={18} color="#fff" strokeWidth={2.2} />
        </div>
        <div>
          <Typography.Text strong style={{ display: 'block', lineHeight: 1.2, fontSize: 14 }}>
            智鲑投喂
          </Typography.Text>
          <Typography.Text type="secondary" style={{ fontSize: 10 }}>
            养殖管理系统 v2
          </Typography.Text>
        </div>
      </div>

      <div className="sider-menu-scroll">
        <Menu
          mode="inline"
          selectedKeys={[pathname]}
          defaultOpenKeys={['main', 'ops']}
          items={menuItems}
          style={{
            borderRight: 0,
            background: 'transparent',
            paddingTop: 8,
          }}
        />
      </div>

      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          gap: 10,
          padding: '12px 16px',
          borderTop: '1px solid #eaedf1',
          flexShrink: 0,
        }}
      >
        <Avatar size={32} style={{ background: '#1664ff', flexShrink: 0 }}>
          {initial}
        </Avatar>
        <div style={{ flex: 1, minWidth: 0 }}>
          <Typography.Text strong style={{ display: 'block', fontSize: 13, lineHeight: 1.2 }}>
            {user?.display_name ?? '未登录'}
          </Typography.Text>
          <Typography.Text type="secondary" style={{ fontSize: 11 }}>
            {user?.role ? ROLE_LABELS[user.role] : ''}
          </Typography.Text>
        </div>
        <button
          type="button"
          onClick={logout}
          style={{
            background: 'transparent',
            border: 'none',
            color: '#737a87',
            cursor: 'pointer',
            padding: 4,
          }}
          title="退出登录"
        >
          <LogOut size={16} />
        </button>
      </div>
    </>
  );

  return (
    <AntLayout hasSider style={{ height: '100vh', overflow: 'hidden' }}>
      {!isMobile && (
        <div
          style={{
            width: 240,
            flexShrink: 0,
            background: '#fcfdfe',
            borderRight: '1px solid #eaedf1',
            display: 'flex',
            flexDirection: 'column',
            height: '100%',
            overflow: 'hidden',
          }}
        >
          {siderContent}
        </div>
      )}

      <Drawer
        placement="left"
        open={isMobile && drawerOpen}
        onClose={() => setDrawerOpen(false)}
        size={260}
        styles={{
          body: {
            padding: 0,
            background: '#fcfdfe',
            display: 'flex',
            flexDirection: 'column',
            height: '100%',
          },
        }}
        closable={false}
      >
        {siderContent}
      </Drawer>

      <AntLayout style={{ flex: 1, minWidth: 0, overflow: 'hidden' }}>
        <Header
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: 12,
            padding: '0 16px',
            borderBottom: '1px solid #eaedf1',
          }}
        >
          {isMobile && (
            <Button type="text" icon={<MenuIcon size={20} />} onClick={() => setDrawerOpen(true)} />
          )}
          <Typography.Text style={{ color: '#737a87', fontSize: 13 }}>
            青岛鳌山湾养殖场
          </Typography.Text>
          <div style={{ flex: 1 }} />
          <Typography.Text style={{ color: '#737a87', fontSize: 12 }}>{dateStr}</Typography.Text>
          <Typography.Text strong style={{ fontSize: 14 }}>
            {timeStr}
          </Typography.Text>
          <Badge dot color="#d7312a">
            <Bell size={18} color="#737a87" />
          </Badge>
        </Header>

        <Content
          style={{
            padding: isMobile ? 12 : 24,
            overflow: 'auto',
            flex: 1,
            minHeight: 0,
            boxSizing: 'border-box',
          }}
        >
          <Outlet />
        </Content>
      </AntLayout>
    </AntLayout>
  );
}
