import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { Activity, Lock } from 'lucide-react';
import { api } from '../api/client';
import { StatusBadge } from '../components/StatusBadge';
import type { PublicStatusPage as PublicStatusData } from '../types';

export const PublicStatusPage: React.FC = () => {
  const { slug } = useParams<{ slug: string }>();
  const [data, setData] = useState<PublicStatusData | null>(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!slug) return;
    api
      .get<PublicStatusData>(`/api/public/status/${slug}`)
      .then(setData)
      .catch((err) => setError(err instanceof Error ? err.message : 'Status page unavailable'))
      .finally(() => setLoading(false));
  }, [slug]);

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 text-slate-900 dark:text-slate-100 px-4 py-12">
      <div className="max-w-3xl mx-auto space-y-8">
        <div className="flex items-center justify-between">
          <Link to="/" className="inline-flex items-center gap-2 text-sm font-bold">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-600 text-white">
              <Activity className="h-4 w-4" />
            </div>
            CloudWatchdog Status
          </Link>
        </div>

        {loading ? (
          <div className="h-48 rounded-2xl bg-slate-200/70 dark:bg-slate-900 animate-pulse" />
        ) : error ? (
          <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-10 text-center space-y-3">
            <Lock className="h-8 w-8 mx-auto text-slate-400" />
            <h1 className="text-xl font-bold">Status Page Unavailable</h1>
            <p className="text-sm text-slate-500">{error}</p>
          </div>
        ) : (
          data && (
            <>
              <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 shadow-sm">
                <div className="flex flex-wrap items-center justify-between gap-4">
                  <div>
                    <h1 className="text-2xl font-bold">{data.title}</h1>
                    <p className="mt-1 text-sm text-slate-500">{data.description}</p>
                  </div>
                  <StatusBadge status={data.overall_status} />
                </div>
              </div>

              <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-hidden">
                <div className="px-6 py-4 border-b border-slate-200 dark:border-slate-800 font-bold text-sm">
                  Monitored Services
                </div>
                {data.monitors.length === 0 ? (
                  <div className="p-6 text-center text-xs text-slate-500">No services published yet.</div>
                ) : (
                  <div className="divide-y divide-slate-200 dark:divide-slate-800">
                    {data.monitors.map((m, idx) => (
                      <div key={idx} className="px-6 py-4 flex items-center justify-between gap-4">
                        <div>
                          <div className="font-semibold text-sm">{m.name}</div>
                          <div className="text-xs text-slate-500">
                            Uptime: {m.uptime_percentage.toFixed(2)}%
                            {m.last_response_time_ms != null ? ` • ${m.last_response_time_ms.toFixed(0)} ms` : ''}
                          </div>
                        </div>
                        <StatusBadge status={m.status} />
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-hidden">
                <div className="px-6 py-4 border-b border-slate-200 dark:border-slate-800 font-bold text-sm">
                  Recent Incidents
                </div>
                {data.recent_incidents.length === 0 ? (
                  <div className="p-6 text-center text-xs text-slate-500">No recent incidents reported.</div>
                ) : (
                  <div className="divide-y divide-slate-200 dark:divide-slate-800">
                    {data.recent_incidents.map((inc) => (
                      <div key={inc.incident_id} className="px-6 py-4 flex items-center justify-between gap-4">
                        <div>
                          <div className="text-sm font-semibold">{inc.monitor_name}</div>
                          <div className="text-xs text-slate-500">
                            {inc.cause} • {new Date(inc.started_at).toLocaleString()}
                          </div>
                        </div>
                        <StatusBadge status={inc.status} />
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </>
          )
        )}
      </div>
    </div>
  );
};
