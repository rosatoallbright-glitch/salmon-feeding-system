import { Activity } from 'lucide-react';

export default function Dashboard() {
  return (
    <section>
      <div className="page-heading">
        <div>
          <p className="eyebrow">运行概览</p>
          <h1>仪表盘</h1>
        </div>
      </div>
      <section className="empty-panel">
        <Activity size={26} />
        <div>
          <h2>仪表盘（M2 开发中）</h2>
          <p>养殖池概览、今日投喂汇总和告警汇总将在 M2 接入后显示。</p>
        </div>
      </section>
    </section>
  );
}