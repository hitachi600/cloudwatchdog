import React, { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Globe, Play, Plus, Server, Trash2 } from 'lucide-react';
import { api } from '../api/client';
import { AppShell } from '../components/AppShell';
import { EmptyState } from '../components/EmptyState';
import { MonitorModal } from '../components/MonitorModal';
import { StatusBadge } from '../components/StatusBadge';
import type { Monitor, MonitorType } from '../types';

export const MonitorsPage: React.FC<{ monitorType: MonitorType }> = ({ monitorType }) => {
  const [monitors, setMonitors] = useState<Monitor[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [checkingId, setCheckingId] = useState<string | null>(null);
  const [modalOpen, setModalOpen] = useState(false);

  const isApi = monitorType === 'api';

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await api.get<Monitor[]>(`/api/monitors?monitor_type=${monitorType}`);
      setMonitors(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed loading monitors');
    } finally {
      setLoading(false);
    }
  }, [monitorType]);

  useEffect(() => {
    load();
  }, [load]);

  const runCheckNow = async (id: string) => {
    setCheckingId(id);
    try {
      const updated = await api.post<Monitor>(`/api/monitors/${id}/check`);
      setMonitors((prev) => prev.map((m) => (m.monitor_id === id ? updated : m)));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Check failed');
    } finally {
      setCheckingId(null);
    }
  };

  const handleDelete = async (id: string, name: string) => {
    if (!window.confirm(`Delete monitor "${name}"?`)) return;
    try {
      await api.del(`/api/monitors/${id}`);
      setMonitors((prev) => prev.filter((m) => m.monitor_id !== id));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Delete failed');
    }
  };

  return (
    <AppShell
      title={isApi ? 'REST API Monitors' : 'Website Monitors'}
      subtitle={
        isApi
          ? 'Monitor GET/POST endpoints with encrypted headers, status codes, and response latency.'
          : 'Track website HTTP availability, response times, and TLS certificates.'
      }
      actions={
        <button
          type="button"
          onClick={() => setModalOpen(true)}
          className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-brand-700"
        >
          <Plus className="h-4 w-4" /> Add {isApi ? 'API' : 'Website'}
        </button>
      }
    >
      {error && (
        <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-4 text-sm text-rose-600 dark:text-rose-400">
          {error}
        </div>
      )}

      {loading ? (
        <div className="space-y-3">
          {[...Array(2)].map((_, i) => (
            <div key={i} className="h-24 rounded-xl bg-slate-200/70 dark:bg-slate-900 animate-pulse" />
          ))}
        </div>
      ) : monitors.length === 0 ? (
        <EmptyState
          icon={isApi ? Server : Globe}
          title={`No ${isApi ? 'API' : 'website'} monitors yet`}
          description={
            isApi
              ? 'Add a REST API endpoint with custom headers, timeout, and expected status code.'
              : 'Add your storefront, landing page, or SaaS domain to start 5-minute uptime checks.'
          }
          actionLabel={`Add ${isApi ? 'API' : 'Website'} Monitor`}
          onAction={() => setModalOpen(true)}
        />
      ) : (
        <div className="space-y-3">
          {monitors.map((m) => (
            <div
              key={m.monitor_id}
              className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 flex flex-wrap items-center justify-between gap-4 shadow-sm"
            >
              <div className="min-w-0 flex-1">
                <div className="flex items-center gap-2.5 flex-wrap">
                  <Link
                    to={`/monitors/${m.monitor_id}`}
                    className="text-base font-bold text-slate-900 dark:text-white hover:text-brand-600 dark:hover:text-brand-400"
                  >
                    {m.name}
                  </Link>
                  <StatusBadge status={m.status} />
                  <span className="rounded bg-slate-100 dark:bg-slate-800 px-2 py-0.5 font-mono text-[11px] font-semibold">
                    {m.method} {m.expected_status_code}
                  </span>
                </div>
                <p className="mt-1 truncate font-mono text-xs text-slate-500 dark:text-slate-400">{m.url}</p>
                <div className="mt-2 flex flex-wrap items-center gap-4 text-xs text-slate-500 dark:text-slate-400">
                  <span>Uptime: {m.uptime_percentage.toFixed(2)}%</span>
                  <span>
                    Latency: {m.last_response_time_ms != null ? `${m.last_response_time_ms.toFixed(0)} ms` : 'Pending'}
                  </span>
                  <span>
                    Last checked: {m.last_checked_at ? new Date(m.last_checked_at).toLocaleString() : 'Never'}
                  </span>
                  {m.ssl_info.days_remaining != null && <span>SSL: {m.ssl_info.days_remaining}d left</span>}
                </div>
              </div>

              <div className="flex items-center gap-2">
                <button
                  type="button"
                  disabled={checkingId === m.monitor_id}
                  onClick={() => runCheckNow(m.monitor_id)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 dark:border-slate-700 px-3 py-1.5 text-xs font-semibold hover:bg-slate-100 dark:hover:bg-slate-800 disabled:opacity-50"
                >
                  <Play className="h-3.5 w-3.5" />
                  {checkingId === m.monitor_id ? 'Checking...' : 'Check Now'}
                </button>
                <Link
                  to={`/monitors/${m.monitor_id}`}
                  className="rounded-lg border border-slate-200 dark:border-slate-700 px-3 py-1.5 text-xs font-semibold hover:bg-slate-100 dark:hover:bg-slate-800"
                >
                  Details
                </Link>
                <button
                  type="button"
                  onClick={() => handleDelete(m.monitor_id, m.name)}
                  className="rounded-lg border border-slate-200 dark:border-slate-700 p-1.5 text-slate-400 hover:text-rose-500 hover:border-rose-500/40"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {modalOpen && (
        <MonitorModal
          defaultType={monitorType}
          onClose={() => setModalOpen(false)}
          onSaved={(saved) => {
            setModalOpen(false);
            setMonitors((prev) => [...prev, saved]);
          }}
        />
      )}
    </AppShell>
  );
};
