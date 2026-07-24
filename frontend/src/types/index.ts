export type UserRole = 'admin' | 'manager' | 'technician';

export interface User {
  id: string;
  username: string;
  role: UserRole;
  display_name: string;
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
