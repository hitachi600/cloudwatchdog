import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Activity, AlertTriangle, CheckCircle2, Clock, Globe, Plus, RefreshCw, Server, XCircle } from 'lucide-react';
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { api } from '../api/client';
import { AppShell } from '../components/AppShell';
import { EmptyState } from '../components/EmptyState';
import { MonitorModal } from '../components/MonitorModal';
import { StatusBadge } from '../components/StatusBadge';
import type { DashboardSummary } from '../types';

export const DashboardPage: React.FC = () => {
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [showCreate, setShowCreate] = useState(false);

  const loadSummary = async () => {
    setError('');
    try {
      const data = await api.get<DashboardSummary>('/api/dashboard/summary');
      setSummary(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed loading dashboard');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadSummary();
  }, []);

  const kpiCards = summary
    ? [
        { label: 'Monitored Websites', value: summary.total_websites, icon: Globe, accent: 'text-brand-500' },
        { label: 'Monitored APIs', value: summary.total_apis, icon: Server, accent: 'text-indigo-500' },
        { label: 'Healthy Services', value: summary.healthy_services, icon: CheckCircle2, accent: 'text-emerald-500' },
        { label: 'Down Services', value: summary.down_services, icon: XCircle, accent: 'text-rose-500' },
        {
          label: 'Avg Response Time',
          value: `${summary.average_response_time_ms.toFixed(1)} ms`,
          icon: Clock,
          accent: 'text-amber-500',
        },
        {
          label: 'Overall Uptime',
          value: `${summary.overall_uptime_percentage.toFixed(2)}%`,
          icon: Activity,
          accent: 'text-emerald-500',
        },
      ]
    : [];

  return (
    <AppShell
      title="Reliability Dashboard"
      subtitle="Live availability, latency trends, and incident telemetry across your endpoints."
      actions={
        <>
          <button
            type="button"
            onClick={loadSummary}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 dark:border-slate-700 px-3 py-2 text-xs font-semibold hover:bg-slate-100 dark:hover:bg-slate-800"
          >
            <RefreshCw className="h-3.5 w-3.5" /> Refresh
          </button>
          <button
            type="button"
            onClick={() => setShowCreate(true)}
            className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-brand-700"
          >
            <Plus className="h-4 w-4" /> Add Monitor
          </button>
        </>
      }
    >
      {error && (
        <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-4 text-sm text-rose-600 dark:text-rose-400">
          {error}
        </div>
      )}

      {loading ? (
        <div className="grid grid-cols-2 lg:grid-cols-3 gap-4">
          {[...Array(6)].map((_, i) => (
            <div key={i} className="h-28 rounded-xl bg-slate-200/70 dark:bg-slate-900 animate-pulse" />
          ))}
        </div>
      ) : summary && summary.total_monitors === 0 ? (
        <EmptyState
          icon={Activity}
          title="No monitors configured yet"
          description="Add your first website URL or REST API endpoint to start tracking uptime, latency, SSL expiration, and incidents."
          actionLabel="Create First Monitor"
          onAction={() => setShowCreate(true)}
        />
      ) : (
        summary && (
          <>
            <div className="grid grid-cols-2 lg:grid-cols-3 gap-4">
              {kpiCards.map(({ label, value, icon: Icon, accent }) => (
                <div
                  key={label}
                  className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-sm"
                >
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                      {label}
                    </span>
                    <Icon className={`h-4 w-4 ${accent}`} />
                  </div>
                  <div className="mt-3 text-2xl font-bold text-slate-900 dark:text-white">{value}</div>
                </div>
              ))}
            </div>

            <div className="grid lg:grid-cols-2 gap-6">
              <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5">
                <h2 className="text-sm font-bold text-slate-900 dark:text-white mb-4">24h Availability Trend (%)</h2>
                {summary.availability_trends.length === 0 ? (
                  <div className="h-56 flex items-center justify-center text-xs text-slate-500">
                    Run a monitor check to populate availability trends.
                  </div>
                ) : (
                  <div className="h-56">
                    <ResponsiveContainer width="100%" height="100%">
                      <AreaChart data={summary.availability_trends}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                        <XAxis dataKey="label" tick={{ fontSize: 11 }} />
                        <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                        <Tooltip />
                        <Area
                          type="monotone"
                          dataKey="uptime_pct"
                          name="Uptime %"
                          stroke="#10b981"
                          fill="#10b981"
                          fillOpacity={0.18}
                        />
                      </AreaChart>
                    </ResponsiveContainer>
                  </div>
                )}
              </div>

              <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5">
                <h2 className="text-sm font-bold text-slate-900 dark:text-white mb-4">24h Average Latency (ms)</h2>
                {summary.availability_trends.length === 0 ? (
                  <div className="h-56 flex items-center justify-center text-xs text-slate-500">
                    Run a monitor check to populate response latency metrics.
                  </div>
                ) : (
                  <div className="h-56">
                    <ResponsiveContainer width="100%" height="100%">
                      <AreaChart data={summary.availability_trends}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                        <XAxis dataKey="label" tick={{ fontSize: 11 }} />
                        <YAxis tick={{ fontSize: 11 }} />
                        <Tooltip />
                        <Area
                          type="monotone"
                          dataKey="avg_response_ms"
                          name="Latency (ms)"
                          stroke="#6366f1"
                          fill="#6366f1"
                          fillOpacity={0.2}
                        />
                      </AreaChart>
                    </ResponsiveContainer>
                  </div>
                )}
              </div>
            </div>

            <div className="grid lg:grid-cols-2 gap-6">
              <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5">
                <div className="flex items-center justify-between mb-4">
                  <h2 className="text-sm font-bold text-slate-900 dark:text-white">Recent Incidents</h2>
                  <Link to="/incidents" className="text-xs font-semibold text-brand-600 dark:text-brand-400 hover:underline">
                    View all
                  </Link>
                </div>
                {summary.recent_incidents.length === 0 ? (
                  <div className="py-8 text-center text-xs text-slate-500">
                    No incidents recorded. All monitored endpoints are operating smoothly.
                  </div>
                ) : (
                  <div className="space-y-3">
                    {summary.recent_incidents.slice(0, 5).map((inc) => (
                      <div
                        key={inc.incident_id}
                        className="flex items-start justify-between gap-3 rounded-lg border border-slate-200 dark:border-slate-800 p-3"
                      >
                        <div className="min-w-0">
                          <div className="flex items-center gap-2">
                            <AlertTriangle className="h-3.5 w-3.5 text-rose-500 shrink-0" />
                            <span className="truncate text-sm font-semibold">{inc.monitor_name}</span>
                          </div>
                          <p className="mt-1 truncate text-xs text-slate-500">{inc.cause}</p>
                        </div>
                        <StatusBadge status={inc.status} />
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5">
                <h2 className="text-sm font-bold text-slate-900 dark:text-white mb-4">Recent Monitoring Activity</h2>
                {summary.recent_checks.length === 0 ? (
                  <div className="py-8 text-center text-xs text-slate-500">
                    No check executions yet. Trigger a check from Websites or REST APIs.
                  </div>
                ) : (
                  <div className="space-y-2.5">
                    {summary.recent_checks.slice(0, 6).map((chk, idx) => (
                      <Link
                        key={`${chk.monitor_id}-${chk.checked_at}-${idx}`}
                        to={`/monitors/${chk.monitor_id}`}
                        className="flex items-center justify-between rounded-lg border border-slate-200 dark:border-slate-800 px-3 py-2.5 hover:bg-slate-50 dark:hover:bg-slate-800/50 transition"
                      >
                        <div className="min-w-0">
                          <div className="truncate text-xs font-semibold text-slate-900 dark:text-white">
                            {chk.monitor_name}
                          </div>
                          <div className="text-[11px] text-slate-500">
                            {new Date(chk.checked_at).toLocaleString()} • HTTP {chk.status_code ?? 'ERR'}
                          </div>
                        </div>
                        <div className="flex items-center gap-3 shrink-0">
                          <span className="font-mono text-xs text-slate-600 dark:text-slate-300">
                            {chk.response_time_ms != null ? `${chk.response_time_ms.toFixed(0)} ms` : '--'}
                          </span>
                          <StatusBadge status={chk.is_up ? 'UP' : 'DOWN'} />
                        </div>
                      </Link>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </>
        )
      )}

      {showCreate && (
        <MonitorModal
          defaultType="website"
          onClose={() => setShowCreate(false)}
          onSaved={() => {
            setShowCreate(false);
            loadSummary();
          }}
        />
      )}
    </AppShell>
  );
};
