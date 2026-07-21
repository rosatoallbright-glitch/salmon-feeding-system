import {
  Bell,
  Fish,
  LayoutDashboard,
  LogOut,
  Settings,
  Waves,
} from 'lucide-react';
import { NavLink, Outlet } from 'react-router-dom';

import { useAuth } from '../hooks/use-auth';

const navItems = [
  { to: '/dashboard', label: '仪表盘', icon: LayoutDashboard },
  { to: '/pools', label: '养殖池', icon: Waves },
  { to: '/analytics', label: '数据分析', icon: LayoutDashboard },
  { to: '/alerts', label: '告警管理', icon: Bell },
  { to: '/settings', label: '系统设置', icon: Settings },
];

export default function Layout() {
  const { user, logout } = useAuth();
  const initial = user?.display_name?.charAt(0) ?? '用户';

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-mark" aria-hidden="true">
            <Fish size={22} strokeWidth={2.2} />
          </span>
          <span>
            <strong>智能投喂</strong>
            <small>养殖管理系统</small>
          </span>
        </div>

        <nav aria-label="主导航">
          {navItems.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) => (isActive ? 'nav-item active' : 'nav-item')}
            >
              <Icon size={18} />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-footer">
          <span>M1 基础框架</span>
        </div>
      </aside>

      <div className="workspace">
        <header className="topbar">
          <span>默认养殖场</span>
          <div className="user-chip" aria-label="当前用户">
            <span className="avatar">{initial}</span>
            <span>{user?.display_name ?? '未登录'}</span>
            <button
              type="button"
              className="logout-button"
              onClick={logout}
              aria-label="退出登录"
            >
              <LogOut size={16} />
              <span>退出</span>
            </button>
          </div>
        </header>

        <main className="content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}