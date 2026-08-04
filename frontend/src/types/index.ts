export type UserRole = 'admin' | 'manager' | 'technician';

export interface User {
  id: string;
  username: string;
  role: UserRole;
  display_name: string;
  is_active?: boolean;
  created_at?: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}

export interface ErrorBody {
  title: string;
  status: number;
  detail: string;
  request_id: string;
}

export class ApiError extends Error {
  status: number;
  body: ErrorBody;

  constructor(status: number, body: ErrorBody) {
    super(body.detail || `HTTP ${status}`);
    this.name = 'ApiError';
    this.status = status;
    this.body = body;
  }
}

export class NetworkError extends Error {
  constructor(message = '网络连接失败') {
    super(message);
    this.name = 'NetworkError';
  }
}

// ═══ M2 业务类型 ═══

export type PoolStatus = 'empty' | 'stocked' | 'active' | 'harvested';

export interface Pool {
  id: string;
  name: string;
  zone: string;
  fish_species: string;
  stocking_date: string;
  stocking_count: number;
  initial_avg_weight: number;
  current_avg_weight: number;
  status: PoolStatus;
  created_at?: string;
}

export interface EnvPoint {
  time?: string;
  pool_id: string;
  temperature?: number;
  dissolved_oxygen?: number;
  ph?: number;
  ammonia_nitrogen?: number;
  source: string;
}

export interface FeedingInput {
  water_temp: number;
  body_weight: number;
  fish_count: number;
  dissolved_oxygen?: number;
}

export interface FeedingResult {
  feed_intake_per_fish: number;
  daily_amount_kg: number;
  feed_rate_pct: number;
  frequency_per_day: number;
  pellet_size_mm: string;
  env_label: string;
  model_used: string;
}

export interface FeedingRecord {
  id: string;
  pool_id: string;
  record_time?: string;
  temperature?: number;
  avg_body_weight: number;
  fish_count: number;
  suggested_amount: number;
  actual_amount: number;
  deviation_rate?: number;
  is_abnormal: boolean;
  operator: string;
  note?: string;
  created_at?: string;
}

export interface FeedingRecordCreate {
  pool_id: string;
  temperature?: number;
  avg_body_weight: number;
  fish_count: number;
  suggested_amount: number;
  actual_amount: number;
  note?: string;
}

export interface GrowthRecord {
  id: string;
  pool_id: string;
  record_date: string;
  avg_weight: number;
  sample_count: number;
  created_at?: string;
}

export interface SimulatorStatus {
  running: boolean;
}

export interface SeedResult {
  pools_created?: number;
  skipped?: boolean;
  message?: string;
  [key: string]: unknown;
}

// ═══ M3 告警类型 ═══

export type AlertLevel = 'P0' | 'P1' | 'P2';
export type AlertStatus = 'active' | 'acknowledged' | 'recovered';

export interface AlertRule {
  id: string;
  code: string;
  name: string;
  metric: string | null;
  operator: string | null;
  threshold: number;
  level: AlertLevel;
  enabled: boolean;
  notify_wechat: boolean;
  created_at?: string;
  updated_at?: string;
}

export interface Alert {
  id: string;
  pool_id: string | null;
  pool_name: string | null;
  rule_code: string;
  level: AlertLevel;
  metric: string;
  trigger_value: number | null;
  threshold: number | null;
  status: AlertStatus;
  triggered_at: string | null;
  recovered_at: string | null;
  acked_by: string | null;
  acked_at: string | null;
  created_at: string | null;
}

export interface AlertListResponse {
  data: Alert[];
  total: number;
  page: number;
  size: number;
}

export interface AlertDashboardSummary {
  active_p0: number;
  active_p1: number;
  active_p2: number;
  total_active: number;
  recent_alerts: Alert[];
}

export interface AlertRuleCreate {
  code: string;
  name: string;
  metric: string | null;
  operator: string | null;
  threshold: number;
  level: AlertLevel;
  enabled: boolean;
  notify_wechat: boolean;
}

export interface AlertRuleUpdate {
  name?: string;
  metric?: string | null;
  operator?: string | null;
  threshold?: number;
  level?: AlertLevel;
  notify_wechat?: boolean;
}

export interface AlertWsPayload {
  type: 'new' | 'status_change';
  alert: Alert;
}

// ═══ M4 数据分析类型 ═══

export interface FcrResult {
  pool_id: string;
  total_feed_kg: number;
  initial_biomass_kg: number;
  final_biomass_kg: number;
  biomass_gain_kg: number;
  bfcr: number;
  efcr: number;
  fcr_label: string;
  daily_feed_kg: number;
}

export interface WeeklyFcrPoint {
  week_start: string;
  total_feed_kg: number;
  biomass_gain_kg: number;
  bfcr: number;
}

export interface FcrTrend {
  pool_id: string;
  points: WeeklyFcrPoint[];
}

export interface GrowthPoint {
  day_of_culture: number;
  avg_weight: number;
  record_date: string;
}

export interface GrowthResult {
  pool_id: string;
  points: GrowthPoint[];
  sgr: number;
  label: string;
}

export interface EfficiencyPoint {
  date: string;
  total_suggested_kg: number;
  total_actual_kg: number;
  deviation_pct: number;
}

export interface EfficiencyResult {
  pool_id: string;
  abnormal_rate: number;
  deviation_avg: number;
  trend: EfficiencyPoint[];
}

export interface AnalyticsSummary {
  active_pools: number;
  total_feed_kg: number;
}

// ═══ M4 批次类型 ═══

export type BatchStatus = 'active' | 'completed' | 'cancelled';

export interface Batch {
  id: string;
  name: string;
  pool_id?: string | null;
  start_date: string;
  end_date?: string | null;
  initial_fish_count: number;
  initial_avg_weight: number;
  final_fish_count?: number | null;
  final_avg_weight?: number | null;
  mortality_count: number;
  status: BatchStatus;
  created_at?: string | null;
  updated_at?: string | null;
}

export interface BatchCreate {
  name: string;
  pool_id?: string;
  start_date: string;
  initial_fish_count: number;
  initial_avg_weight: number;
}

export interface BatchHarvest {
  final_fish_count: number;
  final_avg_weight: number;
  mortality_count: number;
}

export interface BatchSummary {
  batch_id: string;
  name: string;
  pool_id?: string | null;
  status: string;
  total_feed_kg: number;
  initial_biomass_kg: number;
  final_biomass_kg: number;
  biomass_gain_kg: number;
  bfcr: number;
  mortality_count: number;
}

// ═══ M4 知识库类型 ═══

export interface KnowledgeDoc {
  id: string;
  filename: string;
  title?: string | null;
  file_type: string;
  chunk_count: number;
  status: 'pending' | 'processing' | 'ready' | 'error';
  source_type?: string | null;
  source_url?: string | null;
  content?: string | null;
  error_msg?: string | null;
  uploaded_at?: string | null;
  processed_at?: string | null;
}

// ═══ M5 用户管理类型 ═══

export interface UserManage extends User {
  is_active: boolean;
  created_at?: string;
}

// ═══ M6 爬取任务 + Agent 类型 ═══

export type CrawlTaskStatus = 'pending' | 'running' | 'paused' | 'completed' | 'failed' | 'aborted';

export interface CrawlTask {
  id: string;
  seed_url: string;
  site_domain: string;
  max_depth: number;
  max_pages: number;
  status: CrawlTaskStatus;
  pages_crawled: number;
  pages_skipped: number;
  chunks_created: number;
  vectors_created: number;
  agent_enabled?: boolean;
  curator_enabled?: boolean;
  scorer_enabled?: boolean;
  error_msg?: string | null;
  started_at?: string | null;
  completed_at?: string | null;
  created_at?: string | null;
}

export interface CrawlRequest {
  seed_url: string;
  max_depth?: number;
  max_pages?: number;
  agent_enabled?: boolean;
}

export interface CrawlPresetSite {
  name: string;
  url: string;
  category: string;
  priority: number;
  lang?: string;
}

export interface KnowledgeStats {
  total_docs: number;
  total_chunks: number;
  ready_docs: number;
  processing_docs: number;
  error_docs: number;
  web_docs: number;
  upload_docs: number;
  vector_dimension: number;
  index_type: string;
  crawl_tasks_total: number;
  crawl_tasks_completed: number;
  crawl_tasks_failed: number;
}

export interface AgentStats {
  agent_enabled: boolean;
  total_decisions: number;
  fallback_rate: number;
  curator_filter_rate: number;
  scorer_retry_rate: number;
  avg_llm_latency_ms: number;
  token_consumption: number;
  estimated_cost_cny: number;
  estimated_saving_cny: number;
}

export interface AgentDecision {
  id: string;
  crawl_task_id?: string | null;
  decision_point: string;
  model_used: string;
  latency_ms: number;
  success: boolean;
  fallback_used: boolean;
  created_at?: string | null;
}

export interface QualityAuditItem {
  id: string;
  title: string;
  source_url?: string | null;
  source_type?: string | null;
  chars: number;
  chunk_count: number;
  status: string;
  quality_score: number;
  issues: string[];
  uploaded_at?: string | null;
}
