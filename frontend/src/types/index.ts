export type MonitorType = 'website' | 'api';
export type HttpMethod = 'GET' | 'POST';
export type MonitorStatus = 'UP' | 'DOWN' | 'UNKNOWN';

export interface CustomerProfile {
  customer_id: string;
  email: string;
  full_name: string;
  company_name: string;
  status_page_slug: string;
  status_page_public: boolean;
  status_page_title: string;
  status_page_description: string;
  alert_email: string;
  alerts_enabled: boolean;
  notify_on_down: boolean;
  notify_on_recovery: boolean;
  notify_on_ssl_expiry: boolean;
  ssl_alert_days: number[];
  plan_name: string;
  max_monitors: number;
  check_interval_seconds: number;
  created_at: string;
}

export interface SSLStatusInfo {
  valid: boolean | null;
  status: 'VALID' | 'EXPIRING_SOON' | 'EXPIRED' | 'ERROR' | 'N/A';
  issuer?: string | null;
  subject?: string | null;
  expires_at?: string | null;
  days_remaining?: number | null;
  error?: string | null;
  checked_at?: string | null;
}

export interface Monitor {
  monitor_id: string;
  customer_id: string;
  name: string;
  monitor_type: MonitorType;
  url: string;
  method: HttpMethod;
  masked_headers: Record<string, string>;
  has_request_body: boolean;
  expected_status_code: number;
  timeout_seconds: number;
  expected_keyword?: string | null;
  check_ssl: boolean;
  is_active: boolean;
  status: MonitorStatus;
  last_checked_at?: string | null;
  last_response_time_ms?: number | null;
  last_status_code?: number | null;
  last_error?: string | null;
  uptime_percentage: number;
  total_checks: number;
  successful_checks: number;
  ssl_info: SSLStatusInfo;
  created_at: string;
  updated_at: string;
}

export interface CheckResult {
  monitor_id: string;
  checked_at: string;
  is_up: boolean;
  status_code?: number | null;
  response_time_ms?: number | null;
  error?: string | null;
  ssl_days_remaining?: number | null;
  ssl_valid?: boolean | null;
}

export interface Incident {
  incident_id: string;
  customer_id: string;
  monitor_id: string;
  monitor_name: string;
  monitor_url: string;
  monitor_type: MonitorType;
  status: 'OPEN' | 'RESOLVED';
  cause: string;
  started_at: string;
  resolved_at?: string | null;
  duration_seconds?: number | null;
}

export interface AlertLog {
  alert_id: string;
  customer_id: string;
  monitor_id: string;
  monitor_name: string;
  alert_type: 'DOWN' | 'RECOVERY' | 'SSL_EXPIRY' | 'TEST';
  recipient: string;
  subject: string;
  delivery_status: 'SENT' | 'FAILED' | 'SKIPPED';
  message: string;
  created_at: string;
}

export interface TrendPoint {
  timestamp: string;
  label: string;
  uptime_pct: number;
  avg_response_ms: number;
  checks_count: number;
}

export interface DashboardSummary {
  total_websites: number;
  total_apis: number;
  total_monitors: number;
  healthy_services: number;
  down_services: number;
  unknown_services: number;
  average_response_time_ms: number;
  overall_uptime_percentage: number;
  open_incidents_count: number;
  ssl_expiring_soon_count: number;
  recent_incidents: Incident[];
  recent_checks: Array<{
    monitor_id: string;
    monitor_name: string;
    monitor_type: MonitorType;
    checked_at: string;
    is_up: boolean;
    status_code?: number | null;
    response_time_ms?: number | null;
    error?: string | null;
  }>;
  availability_trends: TrendPoint[];
}

export interface PublicStatusPage {
  slug: string;
  title: string;
  description: string;
  company_name: string;
  overall_status: 'OPERATIONAL' | 'DEGRADED' | 'OUTAGE' | 'NO_MONITORS';
  monitors: Array<{
    name: string;
    monitor_type: MonitorType;
    status: MonitorStatus;
    uptime_percentage: number;
    last_response_time_ms?: number | null;
    last_checked_at?: string | null;
  }>;
  recent_incidents: Incident[];
  generated_at: string;
}

export interface ReliabilityReport {
  period: 'daily' | 'weekly';
  generated_at: string;
  period_start: string;
  period_end: string;
  overall_uptime_percentage: number;
  average_response_time_ms: number;
  total_incidents: number;
  total_downtime_seconds: number;
  monitors: Array<{
    monitor_id: string;
    name: string;
    monitor_type: MonitorType;
    url: string;
    uptime_percentage: number;
    total_checks: number;
    failed_checks: number;
    avg_response_time_ms: number;
    incidents_count: number;
    downtime_seconds: number;
    ssl_days_remaining?: number | null;
  }>;
  daily_trends: TrendPoint[];
}

export interface UsageInfo {
  plan_name: string;
  monitors_used: number;
  monitors_limit: number;
  check_interval_seconds: number;
  pilot_customer_cap: number;
  history_retention_days: number;
  aws_region: string;
  estimated_monthly_footprint: string;
}
