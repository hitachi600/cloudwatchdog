import React, { useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, Edit3, Play } from 'lucide-react';
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { api } from '../api/client';
import { AppShell } from '../components/AppShell';
import { MonitorModal } from '../components/MonitorModal';
import { StatusBadge } from '../components/StatusBadge';
import type { CheckResult, Monitor } from '../types';

export const MonitorDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const [monitor, setMonitor] = useState<Monitor | null>(null);
  const [history, setHistory] = useState<CheckResult[]>([]);
  const [loading, setLoading] = useState(true);
  const [checking, setChecking] = useState(false);
  const [editOpen, setEditOpen] = useState(false);
  const [error, setError] = useState('');

  const load = useCallback(async () => {
    if (!id) return;
    setError('');
    try {
      const [mon, checks] = await Promise.all([
        api.get<Monitor>(`/api/monitors/${id}`),
        api.get<CheckResult[]>(`/api/monitors/${id}/history?limit=40`),
      ]);
      setMonitor(mon);
      setHistory(checks);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Monitor not found');
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    load();
  }, [load]);

  const handleCheckNow = async () => {
    if (!id) return;
    setChecking(true);
    try {
      await api.post<Monitor>(`/api/monitors/${id}/check`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Check failed');
    } finally {
      setChecking(false);
    }
  };

  const chartData = [...history]
    .reverse()
    .map((c) => ({
      time: new Date(c.checked_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      latency: c.response_time_ms ?? 0,
    }));

  return (
    <AppShell
      title={monitor ? monitor.name : 'Monitor Details'}
      subtitle={monitor ? monitor.url : 'Detailed endpoint telemetry'}
      actions={
        monitor && (
          <>
            <Link
              to={monitor.monitor_type === 'api' ? '/monitors/apis' : '/monitors/websites'}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 dark:border-slate-700 px-3 py-2 text-xs font-semibold"
            >
              <ArrowLeft className="h-3.5 w-3.5" /> Back
            </Link>
            <button
              type="button"
              onClick={() => setEditOpen(true)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 dark:border-slate-700 px-3 py-2 text-xs font-semibold"
            >
              <Edit3 className="h-3.5 w-3.5" /> Edit
            </button>
            <button
              type="button"
              disabled={checking}
              onClick={handleCheckNow}
              className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-brand-700 disabled:opacity-50"
            >
              <Play className="h-3.5 w-3.5" /> {checking ? 'Running...' : 'Run Check Now'}
            </button>
          </>
        )
      }
    >
      {error && (
        <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-4 text-sm text-rose-600 dark:text-rose-400">
          {error}
        </div>
      )}

      {loading ? (
        <div className="h-48 rounded-xl bg-slate-200/70 dark:bg-slate-900 animate-pulse" />
      ) : (
        monitor && (
          <>
            <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
              <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
                <div className="text-xs text-slate-500">Current Status</div>
                <div className="mt-2">
                  <StatusBadge status={monitor.status} />
                </div>
              </div>
              <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
                <div className="text-xs text-slate-500">Uptime</div>
                <div className="mt-1 text-2xl font-bold">{monitor.uptime_percentage.toFixed(2)}%</div>
              </div>
              <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
                <div className="text-xs text-slate-500">Last Response Time</div>
                <div className="mt-1 text-2xl font-bold font-mono">
                  {monitor.last_response_time_ms != null ? `${monitor.last_response_time_ms.toFixed(0)} ms` : '--'}
                </div>
              </div>
              <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
                <div className="text-xs text-slate-500">SSL Certificate</div>
                <div className="mt-2 flex items-center gap-2">
                  <StatusBadge status={monitor.ssl_info.status} />
                  {monitor.ssl_info.days_remaining != null && (
                    <span className="text-xs text-slate-500">{monitor.ssl_info.days_remaining}d</span>
                  )}
                </div>
              </div>
            </div>

            {Object.keys(monitor.masked_headers).length > 0 && (
              <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5">
                <h2 className="text-sm font-bold mb-2">Encrypted Headers (Masked)</h2>
                <div className="flex flex-wrap gap-2">
                  {Object.entries(monitor.masked_headers).map(([k, v]) => (
                    <span
                      key={k}
                      className="rounded-lg bg-slate-100 dark:bg-slate-800 px-3 py-1 font-mono text-xs"
                    >
                      {k}: {v}
                    </span>
                  ))}
                </div>
              </div>
            )}

            <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5">
              <h2 className="text-sm font-bold mb-4">Response Latency History (ms)</h2>
              {chartData.length === 0 ? (
                <div className="h-52 flex items-center justify-center text-xs text-slate-500">
                  No check history yet. Click "Run Check Now" above.
                </div>
              ) : (
                <div className="h-56">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={chartData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                      <XAxis dataKey="time" tick={{ fontSize: 11 }} />
                      <YAxis tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Area type="monotone" dataKey="latency" stroke="#6366f1" fill="#6366f1" fillOpacity={0.2} />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              )}
            </div>

            <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-hidden">
              <div className="px-5 py-4 border-b border-slate-200 dark:border-slate-800">
                <h2 className="text-sm font-bold">Check Log</h2>
              </div>
              {history.length === 0 ? (
                <div className="p-6 text-center text-xs text-slate-500">No checks recorded yet.</div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-slate-50 dark:bg-slate-800/60 text-slate-500 uppercase">
                      <tr>
                        <th className="px-4 py-3">Timestamp</th>
                        <th className="px-4 py-3">Status</th>
                        <th className="px-4 py-3">HTTP Code</th>
                        <th className="px-4 py-3">Latency</th>
                        <th className="px-4 py-3">Error</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                      {history.map((c, idx) => (
                        <tr key={`${c.checked_at}-${idx}`}>
                          <td className="px-4 py-2.5 whitespace-nowrap">{new Date(c.checked_at).toLocaleString()}</td>
                          <td className="px-4 py-2.5">
                            <StatusBadge status={c.is_up ? 'UP' : 'DOWN'} />
                          </td>
                          <td className="px-4 py-2.5 font-mono">{c.status_code ?? '--'}</td>
                          <td className="px-4 py-2.5 font-mono">
                            {c.response_time_ms != null ? `${c.response_time_ms.toFixed(1)} ms` : '--'}
                          </td>
                          <td className="px-4 py-2.5 text-rose-500">{c.error || '—'}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </>
        )
      )}

      {editOpen && monitor && (
        <MonitorModal
          defaultType={monitor.monitor_type}
          initial={monitor}
          onClose={() => setEditOpen(false)}
          onSaved={(saved) => {
            setEditOpen(false);
            setMonitor(saved);
          }}
        />
      )}
    </AppShell>
  );
};
