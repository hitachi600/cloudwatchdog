import React, { useEffect, useState } from 'react';
import { Lock, RefreshCw } from 'lucide-react';
import { api } from '../api/client';
import { AppShell } from '../components/AppShell';
import { EmptyState } from '../components/EmptyState';
import { StatusBadge } from '../components/StatusBadge';
import type { Monitor } from '../types';

export const SslPage: React.FC = () => {
  const [monitors, setMonitors] = useState<Monitor[]>([]);
  const [loading, setLoading] = useState(true);
  const [inspectingId, setInspectingId] = useState<string | null>(null);
  const [error, setError] = useState('');

  const load = async () => {
    setError('');
    try {
      const data = await api.get<Monitor[]>('/api/ssl');
      setMonitors(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed loading SSL certificates');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const inspectOne = async (id: string) => {
    setInspectingId(id);
    try {
      const updated = await api.post<Monitor>(`/api/ssl/${id}/inspect`);
      setMonitors((prev) => prev.map((m) => (m.monitor_id === id ? updated : m)));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'SSL inspection failed');
    } finally {
      setInspectingId(null);
    }
  };

  return (
    <AppShell
      title="SSL Certificate Monitoring"
      subtitle="Verify TLS certificate validity, issuer metadata, and remaining days before expiration."
    >
      {error && (
        <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-4 text-sm text-rose-500">{error}</div>
      )}

      {loading ? (
        <div className="h-40 rounded-xl bg-slate-200/70 dark:bg-slate-900 animate-pulse" />
      ) : monitors.length === 0 ? (
        <EmptyState
          icon={Lock}
          title="No HTTPS monitors configured"
          description="Add an https:// website or REST API monitor to automatically track TLS certificate validity and expiration alerts."
        />
      ) : (
        <div className="grid md:grid-cols-2 gap-4">
          {monitors.map((m) => (
            <div
              key={m.monitor_id}
              className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-3 shadow-sm"
            >
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0">
                  <h3 className="text-base font-bold truncate">{m.name}</h3>
                  <p className="text-xs font-mono text-slate-500 truncate">{m.url}</p>
                </div>
                <StatusBadge status={m.ssl_info.status} />
              </div>

              <div className="grid grid-cols-2 gap-3 rounded-lg bg-slate-50 dark:bg-slate-800/60 p-3 text-xs">
                <div>
                  <span className="text-slate-500 block">Days Remaining</span>
                  <span className="text-lg font-bold font-mono">
                    {m.ssl_info.days_remaining != null ? `${m.ssl_info.days_remaining} days` : 'Pending'}
                  </span>
                </div>
                <div>
                  <span className="text-slate-500 block">Expires On</span>
                  <span className="font-medium">
                    {m.ssl_info.expires_at ? new Date(m.ssl_info.expires_at).toLocaleDateString() : 'Not checked'}
                  </span>
                </div>
              </div>

              {m.ssl_info.issuer && (
                <p className="text-[11px] text-slate-500 truncate" title={m.ssl_info.issuer}>
                  Issuer: {m.ssl_info.issuer}
                </p>
              )}
              {m.ssl_info.error && <p className="text-xs text-rose-500">{m.ssl_info.error}</p>}

              <div className="flex justify-end">
                <button
                  type="button"
                  disabled={inspectingId === m.monitor_id}
                  onClick={() => inspectOne(m.monitor_id)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 dark:border-slate-700 px-3 py-1.5 text-xs font-semibold hover:bg-slate-100 dark:hover:bg-slate-800 disabled:opacity-50"
                >
                  <RefreshCw className={`h-3.5 w-3.5 ${inspectingId === m.monitor_id ? 'animate-spin' : ''}`} />
                  Inspect TLS Now
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </AppShell>
  );
};
