import { useState, useMemo } from 'react';
import {
  Button,
  Form,
  Input,
  InputNumber,
  Modal,
  Popconfirm,
  Select,
  Switch,
  Table,
  Tabs,
  Tag,
  Typography,
  Upload,
} from 'antd';
import {
  DeleteOutlined,
  ExportOutlined,
  EyeOutlined,
  PauseCircleOutlined,
  PlayCircleOutlined,
  ReloadOutlined,
  RocketOutlined,
  StopOutlined,
  UploadOutlined,
} from '@ant-design/icons';

import {
  useAgentDecisions,
  useAgentStats,
  useAuditDocs,
  useBatchDelete,
  useCrawlPresets,
  useCrawlTasks,
  useDeleteDoc,
  useFetchUrl,
  useKnowledgeDocs,
  useKnowledgeStats,
  usePauseCrawl,
  useRerunCrawl,
  useResumeCrawl,
  useStartCrawl,
  useStopCrawl,
  useUploadDoc,
} from '../hooks/use-knowledge';
import { DataTable, EmptyState, SectionCard, StatCard } from '../components/ui';
import type { ColumnsType } from '../components/ui';
import type {
  AgentDecision,
  CrawlTask,
  KnowledgeDoc,
  KnowledgeStats,
  QualityAuditItem,
} from '../types';

const docStatusColor: Record<string, string> = {
  pending: '#f59e0b',
  processing: '#0ea5e9',
  ready: '#10b981',
  error: '#ef4444',
};
const docStatusLabel: Record<string, string> = {
  pending: '待处理',
  processing: '处理中',
  ready: '就绪',
  error: '失败',
};

const taskStatusColor: Record<string, string> = {
  pending: '#f59e0b',
  running: '#0ea5e9',
  paused: '#8b5cf6',
  completed: '#10b981',
  failed: '#ef4444',
  aborted: '#6b7280',
};
const taskStatusLabel: Record<string, string> = {
  pending: '等待中',
  running: '运行中',
  paused: '已暂停',
  completed: '已完成',
  failed: '失败',
  aborted: '已中止',
};

export default function KnowledgeBase() {
  const [activeTab, setActiveTab] = useState('docs');

  return (
    <div>
      <Typography.Title level={4}>知识库管理</Typography.Title>
      <Tabs
        activeKey={activeTab}
        onChange={setActiveTab}
        items={[
          { key: 'docs', label: '文档列表', children: <DocsTab /> },
          { key: 'crawl', label: '爬取任务', children: <CrawlTab /> },
          { key: 'agent', label: 'Agent 监控', children: <AgentTab /> },
          { key: 'stats', label: '知识统计', children: <StatsTab /> },
          { key: 'audit', label: '文档审计', children: <AuditTab /> },
          { key: 'upload', label: '上传文档', children: <UploadTab /> },
        ]}
      />
    </div>
  );
}

// ── Tab 1: 文档列表 ──

const CJK_REGEX = /[\u4e00-\u9fff\u3400-\u4dbf\uf900-\ufaff]/g;

function detectLanguage(content: string | null | undefined): 'zh' | 'en' | 'mixed' {
  if (!content) return 'en';
  const cjk = (content.match(CJK_REGEX) || []).length;
  const total = content.replace(/\s/g, '').length;
  if (total === 0) return 'en';
  const ratio = cjk / total;
  if (ratio >= 0.15) return 'zh';
  if (ratio > 0.02) return 'mixed';
  return 'en';
}

function DocsTab() {
  const { data: docs, isLoading } = useKnowledgeDocs();
  const deleteDoc = useDeleteDoc();
  const batchDelete = useBatchDelete();
  const [previewDoc, setPreviewDoc] = useState<KnowledgeDoc | null>(null);
  const [searchText, setSearchText] = useState('');
  const [filterSource, setFilterSource] = useState<string | undefined>(undefined);
  const [filterLang, setFilterLang] = useState<string | undefined>(undefined);
  const [selectedIds, setSelectedIds] = useState<string[]>([]);

  const filteredDocs = useMemo(() => {
    let result = (docs ?? []) as KnowledgeDoc[];
    if (searchText.trim()) {
      const q = searchText.toLowerCase();
      result = result.filter(
        (d) =>
          (d.title || '').toLowerCase().includes(q) ||
          (d.filename || '').toLowerCase().includes(q) ||
          (d.source_url || '').toLowerCase().includes(q)
      );
    }
    if (filterSource) {
      result = result.filter((d) => (d.source_type || '') === filterSource);
    }
    if (filterLang) {
      result = result.filter((d) => detectLanguage(d.content) === filterLang);
    }
    return result;
  }, [docs, searchText, filterSource, filterLang]);

  const columns: ColumnsType<KnowledgeDoc> = [
    {
      title: '来源',
      dataIndex: 'source_type',
      key: 'source',
      width: 70,
      render: (v: string | null) => {
        if (v === 'web') return <Tag color="#0ea5e9">爬取</Tag>;
        if (v === 'upload') return <Tag color="#8b5cf6">上传</Tag>;
        return <Tag>—</Tag>;
      },
    },
    {
      title: '文件名/标题',
      dataIndex: 'title',
      key: 'title',
      ellipsis: true,
      render: (v: string | null, r: KnowledgeDoc) => v || r.filename || '—',
    },
    { title: '格式', dataIndex: 'file_type', key: 'file_type', width: 60 },
    { title: '分块', dataIndex: 'chunk_count', key: 'chunk_count', width: 60 },
    {
      title: '语言',
      key: 'lang',
      width: 70,
      render: (_: unknown, r: KnowledgeDoc) => {
        const lang = detectLanguage(r.content);
        if (lang === 'zh') return <Tag color="#10b981">中文</Tag>;
        if (lang === 'mixed') return <Tag color="#f59e0b">混合</Tag>;
        return <Tag color="#ef4444">英文</Tag>;
      },
    },
    {
      title: '源 URL',
      dataIndex: 'source_url',
      key: 'source_url',
      width: 140,
      ellipsis: true,
      render: (v: string | null) =>
        v ? (
          <a href={v} target="_blank" rel="noopener noreferrer" style={{ fontSize: 12 }}>
            <ExportOutlined /> 打开原文
          </a>
        ) : (
          <Typography.Text type="secondary">—</Typography.Text>
        ),
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      width: 80,
      render: (s: string) => (
        <Tag color={docStatusColor[s] || '#8b8b8b'}>{docStatusLabel[s] || s}</Tag>
      ),
    },
    { title: '时间', dataIndex: 'uploaded_at', key: 'uploaded_at', width: 160 },
    {
      title: '操作',
      key: 'action',
      width: 120,
      render: (_: unknown, r: KnowledgeDoc) => (
        <span style={{ display: 'flex', gap: 4 }}>
          <Button size="small" icon={<EyeOutlined />} onClick={() => setPreviewDoc(r)}>
            内容
          </Button>
          <Popconfirm title="确认删除？" onConfirm={() => deleteDoc.mutate(r.id)}>
            <Button danger size="small" icon={<DeleteOutlined />} />
          </Popconfirm>
        </span>
      ),
    },
  ];

  const rowSelection = {
    selectedRowKeys: selectedIds,
    onChange: (keys: React.Key[]) => setSelectedIds(keys as string[]),
  };

  const stats = useMemo(() => {
    const all = (docs ?? []) as KnowledgeDoc[];
    const zh = all.filter((d) => detectLanguage(d.content) === 'zh').length;
    const en = all.filter((d) => detectLanguage(d.content) === 'en').length;
    const mixed = all.filter((d) => detectLanguage(d.content) === 'mixed').length;
    return { total: all.length, zh, en, mixed };
  }, [docs]);

  return (
    <div>
      <SectionCard title="筛选与搜索" style={{ marginBottom: 16 }}>
        <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap', alignItems: 'center' }}>
          <Input.Search
            placeholder="搜索标题、文件名或 URL..."
            value={searchText}
            onChange={(e) => setSearchText(e.target.value)}
            style={{ width: 320 }}
            allowClear
          />
          <Select
            placeholder="来源筛选"
            allowClear
            value={filterSource}
            onChange={setFilterSource}
            style={{ width: 120 }}
            options={[
              { value: 'web', label: '爬取' },
              { value: 'upload', label: '上传' },
            ]}
          />
          <Select
            placeholder="语言筛选"
            allowClear
            value={filterLang}
            onChange={setFilterLang}
            style={{ width: 120 }}
            options={[
              { value: 'zh', label: '中文' },
              { value: 'en', label: '英文' },
              { value: 'mixed', label: '混合' },
            ]}
          />
          <Typography.Text type="secondary" style={{ fontSize: 12 }}>
            共 {stats.total} 篇（中文 {stats.zh} · 英文 {stats.en} · 混合 {stats.mixed}）
            {filteredDocs.length !== stats.total && ` → 筛选后 ${filteredDocs.length} 篇`}
          </Typography.Text>
          {selectedIds.length > 0 && (
            <Popconfirm
              title={`确认删除选中 ${selectedIds.length} 条文档？`}
              onConfirm={() => {
                batchDelete.mutate(selectedIds, {
                  onSuccess: () => setSelectedIds([]),
                });
              }}
            >
              <Button danger icon={<DeleteOutlined />} loading={batchDelete.isPending}>
                批量删除 ({selectedIds.length})
              </Button>
            </Popconfirm>
          )}
        </div>
      </SectionCard>
      <Table
        dataSource={filteredDocs}
        columns={columns as any}
        loading={isLoading}
        rowKey="id"
        rowSelection={rowSelection as any}
        size="small"
        pagination={{ pageSize: 20, showSizeChanger: true, showTotal: (t) => `共 ${t} 条` }}
      />
      <Modal
        title={previewDoc?.title || previewDoc?.filename || '文档内容'}
        open={!!previewDoc}
        onCancel={() => setPreviewDoc(null)}
        footer={null}
        width={800}
      >
        {(previewDoc as any)?.source_url && (
          <p>
            <a href={(previewDoc as any).source_url} target="_blank" rel="noopener noreferrer">
              <ExportOutlined /> 打开原文
            </a>
            <Typography.Text type="secondary" style={{ marginLeft: 12 }}>
              来源：{(previewDoc as any).source_type === 'web' ? '网页抓取' : '手动上传'}
            </Typography.Text>
            <Tag
              color={
                detectLanguage((previewDoc as any)?.content) === 'zh'
                  ? '#10b981'
                  : detectLanguage((previewDoc as any)?.content) === 'mixed'
                    ? '#f59e0b'
                    : '#ef4444'
              }
              style={{ marginLeft: 12 }}
            >
              {detectLanguage((previewDoc as any)?.content) === 'zh'
                ? '中文'
                : detectLanguage((previewDoc as any)?.content) === 'mixed'
                  ? '混合'
                  : '英文'}
            </Tag>
          </p>
        )}
        <pre
          style={{
            maxHeight: 500,
            overflow: 'auto',
            background: '#fafafa',
            padding: 16,
            borderRadius: 8,
            whiteSpace: 'pre-wrap',
            fontSize: 13,
            lineHeight: 1.6,
          }}
        >
          {(previewDoc as any)?.content || '(无内容)'}
        </pre>
      </Modal>
    </div>
  );
}

// ── Tab 2: 爬取任务 ──

function CrawlTab() {
  const { data: tasks, isLoading } = useCrawlTasks();
  const { data: presets } = useCrawlPresets();
  const startCrawl = useStartCrawl();
  const rerunCrawl = useRerunCrawl();
  const pauseCrawl = usePauseCrawl();
  const resumeCrawl = useResumeCrawl();
  const stopCrawl = useStopCrawl();
  const fetchUrl = useFetchUrl();
  const [form] = Form.useForm();
  const [useAgent, setUseAgent] = useState(false);
  const [selectedPreset, setSelectedPreset] = useState<string | undefined>();
  const [quickUrl, setQuickUrl] = useState('');

  const handleQuickFetch = async (url: string) => {
    if (!url.trim()) return;
    await fetchUrl.mutateAsync({ url: url.trim() });
    setQuickUrl('');
  };

  const onPresetSelect = (presetUrl: string) => {
    setSelectedPreset(presetUrl);
    form.setFieldsValue({ seed_url: presetUrl });
  };

  const handleSubmit = async (values: {
    seed_url: string;
    max_depth?: number;
    max_pages?: number;
  }) => {
    await startCrawl.mutateAsync({
      seed_url: values.seed_url,
      max_depth: values.max_depth,
      max_pages: values.max_pages,
      agent_enabled: useAgent,
    });
    form.resetFields();
    setSelectedPreset(undefined);
  };

  const columns: ColumnsType<CrawlTask> = [
    { title: '种子 URL', dataIndex: 'seed_url', key: 'seed_url', ellipsis: true, width: 240 },
    { title: '域名', dataIndex: 'site_domain', key: 'site_domain', width: 140 },
    { title: '深度', dataIndex: 'max_depth', key: 'max_depth', width: 50 },
    { title: '页数', dataIndex: 'max_pages', key: 'max_pages', width: 55 },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      width: 85,
      render: (s: string) => (
        <Tag color={taskStatusColor[s] || '#8b8b8b'}>{taskStatusLabel[s] || s}</Tag>
      ),
    },
    { title: '已爬', dataIndex: 'pages_crawled', key: 'pages_crawled', width: 50 },
    { title: '跳过', dataIndex: 'pages_skipped', key: 'pages_skipped', width: 50 },
    { title: '分块', dataIndex: 'chunks_created', key: 'chunks_created', width: 50 },
    { title: '向量', dataIndex: 'vectors_created', key: 'vectors_created', width: 50 },
    {
      title: 'Agent',
      dataIndex: 'agent_enabled',
      key: 'agent',
      width: 55,
      render: (v: boolean) => (v ? <Tag color="#10b981">开</Tag> : <Tag>关</Tag>),
    },
    { title: '创建时间', dataIndex: 'created_at', key: 'created_at', width: 160 },
    {
      title: '操作',
      key: 'action',
      width: 200,
      render: (_: unknown, r: CrawlTask) => (
        <span style={{ display: 'flex', gap: 4 }}>
          {r.status === 'running' && (
            <Button
              size="small"
              icon={<PauseCircleOutlined />}
              onClick={() => pauseCrawl.mutate(r.id)}
            >
              暂停
            </Button>
          )}
          {r.status === 'paused' && (
            <Button
              size="small"
              icon={<PlayCircleOutlined />}
              onClick={() => resumeCrawl.mutate(r.id)}
            >
              恢复
            </Button>
          )}
          {(r.status === 'running' || r.status === 'paused') && (
            <Popconfirm title="确认中止？" onConfirm={() => stopCrawl.mutate(r.id)}>
              <Button danger size="small" icon={<StopOutlined />}>
                中止
              </Button>
            </Popconfirm>
          )}
          {r.status !== 'running' && r.status !== 'paused' && (
            <Popconfirm title="确认重爬？" onConfirm={() => rerunCrawl.mutate(r.id)}>
              <Button size="small" icon={<ReloadOutlined />}>
                重爬
              </Button>
            </Popconfirm>
          )}
        </span>
      ),
    },
  ];

  return (
    <div>
      <SectionCard title="贴链接入库" style={{ marginBottom: 16 }}>
        <Typography.Text type="secondary" style={{ display: 'block', marginBottom: 8 }}>
          粘贴文章链接，自动抓取→分块→入库，返回质量评分
        </Typography.Text>
        <Input.Search
          value={quickUrl}
          onChange={(e) => setQuickUrl(e.target.value)}
          placeholder="粘贴文章链接，自动抓取入库..."
          enterButton="抓取"
          loading={fetchUrl.isPending}
          onSearch={handleQuickFetch}
          style={{ maxWidth: 520 }}
        />
        {fetchUrl.data && (
          <Typography.Text type="success" style={{ display: 'block', marginTop: 8 }}>
            已入库：{fetchUrl.data.title || fetchUrl.data.filename}（{fetchUrl.data.chunk_count}{' '}
            块）
          </Typography.Text>
        )}
      </SectionCard>
      <SectionCard title="提交爬取任务" style={{ marginBottom: 24 }}>
        <Form
          form={form}
          layout="inline"
          onFinish={handleSubmit}
          initialValues={{ max_depth: 3, max_pages: 500 }}
        >
          <Form.Item label="预设站点">
            <Select
              value={selectedPreset}
              placeholder="选择三文鱼站点..."
              allowClear
              style={{ width: 220 }}
              onChange={onPresetSelect}
              options={(presets ?? []).map((p) => ({
                value: p.url,
                label: `${p.name} (P${p.priority})`,
              }))}
            />
          </Form.Item>
          <Form.Item name="seed_url" rules={[{ required: true, message: '请输入种子 URL' }]}>
            <Input placeholder="https://example.com" style={{ width: 280 }} />
          </Form.Item>
          <Form.Item name="max_depth" label="深度">
            <InputNumber min={1} max={10} style={{ width: 60 }} />
          </Form.Item>
          <Form.Item name="max_pages" label="页数">
            <InputNumber min={1} max={100000} style={{ width: 80 }} />
          </Form.Item>
          <Form.Item label="Agent">
            <Switch checked={useAgent} onChange={setUseAgent} size="small" />
            <Typography.Text type="secondary" style={{ marginLeft: 6, fontSize: 12 }}>
              {useAgent ? 'Curator过滤+Scorer审计' : '纯抓取'}
            </Typography.Text>
          </Form.Item>
          <Form.Item>
            <Button
              type="primary"
              htmlType="submit"
              icon={<RocketOutlined />}
              loading={startCrawl.isPending}
            >
              开始爬取
            </Button>
          </Form.Item>
        </Form>
      </SectionCard>

      <DataTable
        data={(tasks ?? []) as CrawlTask[]}
        columns={columns}
        loading={isLoading}
        emptyText="暂无爬取任务"
      />
    </div>
  );
}

// ── Tab 3: Agent 监控 ──

function AgentTab() {
  const { data: stats, isLoading } = useAgentStats();
  const { data: decisions, isLoading: decLoading } = useAgentDecisions();

  if (isLoading && !stats) return null;
  if (!stats) return null;

  const decCols: ColumnsType<AgentDecision> = [
    {
      title: '决策点',
      dataIndex: 'decision_point',
      key: 'point',
      width: 100,
      render: (v: string) => <Tag>{v}</Tag>,
    },
    { title: '模型', dataIndex: 'model_used', key: 'model', width: 140 },
    {
      title: '延迟',
      dataIndex: 'latency_ms',
      key: 'latency',
      width: 80,
      render: (v: number) => `${v}ms`,
    },
    {
      title: '成功',
      dataIndex: 'success',
      key: 'success',
      width: 70,
      render: (v: boolean) => <Tag color={v ? '#10b981' : '#ef4444'}>{v ? '是' : '否'}</Tag>,
    },
    {
      title: 'Fallback',
      dataIndex: 'fallback_used',
      key: 'fallback',
      width: 90,
      render: (v: boolean) => <Tag color={v ? '#f59e0b' : '#8b8b8b'}>{v ? '降级' : '正常'}</Tag>,
    },
    { title: '时间', dataIndex: 'created_at', key: 'time', width: 180 },
  ];

  if (!stats.agent_enabled) {
    return (
      <SectionCard title="Agent 状态">
        <EmptyState
          title="Agent 未启用"
          description="设置 RAG_AGENT_ENABLED=true 后将在 4 个低频决策点用 LLM 增强内容筛选与分块质量。"
        />
      </SectionCard>
    );
  }

  return (
    <div>
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
          gap: 16,
          marginBottom: 24,
        }}
      >
        <StatCard title="Agent 状态" value="运行中" valueStyle={{ color: '#10b981' }} />
        <StatCard title="总决策数" value={stats.total_decisions} />
        <StatCard title="Fallback 率" value={`${(stats.fallback_rate * 100).toFixed(2)}%`} />
        <StatCard
          title="Curator 过滤率"
          value={`${(stats.curator_filter_rate * 100).toFixed(2)}%`}
        />
        <StatCard title="Scorer 重切率" value={`${(stats.scorer_retry_rate * 100).toFixed(2)}%`} />
        <StatCard title="平均 LLM 延迟" value={stats.avg_llm_latency_ms} unit="ms" />
        <StatCard title="Token 消耗" value={stats.token_consumption} />
        <StatCard title="估算成本" value={`\u00a5${stats.estimated_cost_cny.toFixed(2)}`} />
      </div>
      <SectionCard title="决策历史">
        <DataTable
          data={(decisions ?? []) as AgentDecision[]}
          columns={decCols}
          loading={decLoading}
          emptyText="暂无决策记录"
        />
      </SectionCard>
    </div>
  );
}

// ── Tab 4: 知识统计 ──

function StatsTab() {
  const { data: stats, isLoading } = useKnowledgeStats();

  if (isLoading && !stats) return null;
  if (!stats) return null;

  const s: KnowledgeStats = stats;

  return (
    <div>
      <Typography.Title level={5}>文档与分块</Typography.Title>
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))',
          gap: 16,
          marginBottom: 24,
        }}
      >
        <StatCard title="总文档数" value={s.total_docs} />
        <StatCard title="总分块数" value={s.total_chunks} />
        <StatCard title="就绪文档" value={s.ready_docs} valueStyle={{ color: '#10b981' }} />
        <StatCard title="处理中" value={s.processing_docs} valueStyle={{ color: '#0ea5e9' }} />
        <StatCard title="失败" value={s.error_docs} valueStyle={{ color: '#ef4444' }} />
      </div>

      <Typography.Title level={5}>来源分布</Typography.Title>
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))',
          gap: 16,
          marginBottom: 24,
        }}
      >
        <StatCard title="爬取文档 (web)" value={s.web_docs} />
        <StatCard title="上传文档 (upload)" value={s.upload_docs} />
      </div>

      <Typography.Title level={5}>向量索引</Typography.Title>
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))',
          gap: 16,
          marginBottom: 24,
        }}
      >
        <StatCard title="向量维度" value={s.vector_dimension} />
        <StatCard title="索引类型" value={s.index_type} />
      </div>

      <Typography.Title level={5}>爬取任务</Typography.Title>
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))',
          gap: 16,
        }}
      >
        <StatCard title="任务总数" value={s.crawl_tasks_total} />
        <StatCard
          title="已完成"
          value={s.crawl_tasks_completed}
          valueStyle={{ color: '#10b981' }}
        />
        <StatCard title="失败" value={s.crawl_tasks_failed} valueStyle={{ color: '#ef4444' }} />
      </div>
    </div>
  );
}

// ── Tab: 文档审计 ──

function AuditTab() {
  const { data: items, isLoading } = useAuditDocs();
  const batchDelete = useBatchDelete();
  const [selected, setSelected] = useState<string[]>([]);

  const garbage = (items ?? []).filter((i) => i.quality_score < 60);
  const cols: ColumnsType<QualityAuditItem> = [
    { title: '标题', dataIndex: 'title', key: 'title', ellipsis: true },
    {
      title: '来源',
      dataIndex: 'source_type',
      key: 'src',
      width: 60,
      render: (v: string) =>
        v === 'web' ? <Tag color="#0ea5e9">爬取</Tag> : <Tag color="#8b5cf6">上传</Tag>,
    },
    { title: '字数', dataIndex: 'chars', key: 'chars', width: 60 },
    { title: '分块', dataIndex: 'chunk_count', key: 'chunks', width: 50 },
    {
      title: '评分',
      dataIndex: 'quality_score',
      key: 'score',
      width: 70,
      render: (v: number) => (
        <Tag color={v >= 80 ? '#10b981' : v >= 60 ? '#f59e0b' : '#ef4444'}>{v}分</Tag>
      ),
    },
    {
      title: '问题',
      dataIndex: 'issues',
      key: 'issues',
      width: 200,
      render: (v: string[]) =>
        v.length > 0 ? (
          v.map((s, i) => (
            <Tag key={i} color="#f59e0b" style={{ marginBottom: 2 }}>
              {s}
            </Tag>
          ))
        ) : (
          <Tag color="#10b981">正常</Tag>
        ),
    },
  ];

  const rowSelection = {
    selectedRowKeys: selected,
    onChange: (keys: React.Key[]) => setSelected(keys as string[]),
  };

  return (
    <div>
      <SectionCard title="一键清理垃圾" style={{ marginBottom: 16 }}>
        <Typography.Text>
          低质量文档({garbage.length}条)：
          {garbage.length > 0 ? (
            <Popconfirm
              title={`确认删除 ${garbage.length} 条低质量文档？`}
              onConfirm={() => batchDelete.mutate(garbage.map((g) => g.id))}
            >
              <Button danger size="small" style={{ marginLeft: 8 }} loading={batchDelete.isPending}>
                全部清理
              </Button>
            </Popconfirm>
          ) : (
            ' 无'
          )}
        </Typography.Text>
        {selected.length > 0 && (
          <Popconfirm
            title={`确认删除选中 ${selected.length} 条文档？`}
            onConfirm={() => batchDelete.mutate(selected)}
          >
            <Button danger style={{ marginLeft: 12 }} loading={batchDelete.isPending}>
              删除选中 ({selected.length})
            </Button>
          </Popconfirm>
        )}
      </SectionCard>
      <Table
        dataSource={items ?? []}
        columns={cols}
        loading={isLoading}
        rowKey="id"
        rowSelection={rowSelection as any}
        size="small"
      />
    </div>
  );
}

// ── Tab 5: 上传文档 ──

function UploadTab() {
  const uploadDoc = useUploadDoc();

  return (
    <SectionCard title="上传知识文档">
      <Upload
        accept=".md,.txt"
        showUploadList={false}
        beforeUpload={(file) => {
          uploadDoc.mutate(file);
          return false;
        }}
      >
        <Button icon={<UploadOutlined />} loading={uploadDoc.isPending}>
          上传 Markdown / TXT
        </Button>
      </Upload>
      <Typography.Paragraph type="secondary" style={{ marginTop: 16 }}>
        支持 .md / .txt 格式的领域文档。上传后系统自动分块、向量化并入库，可用于 AI 知识问答。
      </Typography.Paragraph>
    </SectionCard>
  );
}
