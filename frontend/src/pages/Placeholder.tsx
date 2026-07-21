import { Waves } from 'lucide-react';

export default function Placeholder({ title }: { title: string }) {
  return (
    <section>
      <div className="page-heading">
        <div>
          <p className="eyebrow">M2 待开发</p>
          <h1>{title}</h1>
        </div>
      </div>
      <section className="empty-panel">
        <Waves size={26} />
        <div>
          <h2>{title}（占位）</h2>
          <p>该页面将在对应里程碑中实现，当前仅为占位。</p>
        </div>
      </section>
    </section>
  );
}