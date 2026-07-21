import {
  Activity,
  Bell,
  CircleAlert,
  CircleCheck,
  Fish,
  LayoutDashboard,
  Settings,
  Waves,
} from 'lucide-react';
import { useEffect, useState } from 'react';

type BackendStatus = 'checking' | 'online' | 'offline';

const navigation = [
  { label: '仪表盘', icon: LayoutDashboard, active: true },
  { label: '养殖池', icon: Waves, active: false },
  { label: '告警管理', icon: Bell, active: false },
  { label: '系统设置', icon: Settings, active: false },
];

function App() {
  const [backendStatus, setBackendStatus] =
    useState<BackendStatus>('checking');

  useEffect(() => {
    const controller = new AbortController();

    fetch('/health', { signal: controller.signal })
      .then((response) => {
        if (!response.ok) {
          throw new Error(`健康检查失败：${response.status}`);
        }
        setBackendStatus('online');
      })
      .catch((error: unknown) => {
        if (error instanceof DOMException && error.name === 'AbortError') {
          return;
        }
        setBackendStatus('offline');
      });

    return () => controller.abort();
  }, []);

  const statusText = {
    checking: '正在检查',
    online: '服务正常',
    offline: '连接失败',
  }[backendStatus];

  const StatusIcon = backendStatus === 'online' ? CircleCheck : CircleAlert;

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
          {navigation.map(({ label, icon: Icon, active }) => (
            <a
              key={label}
              className={active ? 'nav-item active' : 'nav-item'}
              href={active ? '#dashboard' : `#${label}`}
              aria-current={active ? 'page' : undefined}
            >
              <Icon size={18} />
              <span>{label}</span>
            </a>
          ))}
        </nav>

        <div className="sidebar-footer">
          <Activity size={16} />
          <span>M1 基础框架</span>
        </div>
      </aside>

      <div className="workspace">
        <header className="topbar">
          <span>默认养殖场</span>
          <div className="user-chip" aria-label="当前用户">
            <span className="avatar">管</span>
            <span>系统管理员</span>
          </div>
        </header>

        <main id="dashboard" className="content">
          <div className="page-heading">
            <div>
              <p className="eyebrow">运行概览</p>
              <h1>仪表盘</h1>
            </div>
            <span className={`service-status ${backendStatus}`}>
              <StatusIcon size={17} />
              {statusText}
            </span>
          </div>

          <section className="metric-grid" aria-label="系统概览">
            <article className="metric-item">
              <span>后端服务</span>
              <strong>{statusText}</strong>
              <small>FastAPI /health</small>
            </article>
            <article className="metric-item">
              <span>养殖池</span>
              <strong>0</strong>
              <small>等待 M2 数据接入</small>
            </article>
            <article className="metric-item">
              <span>今日告警</span>
              <strong>0</strong>
              <small>当前无告警记录</small>
            </article>
          </section>

          <section className="empty-panel">
            <Waves size={26} />
            <div>
              <h2>暂无养殖池数据</h2>
              <p>环境监控和投喂汇总将在核心业务模块接入后显示。</p>
            </div>
          </section>
        </main>
      </div>
    </div>
  );
}

export default App;
