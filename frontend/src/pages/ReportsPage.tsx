import React, { useCallback, useEffect, useState } from 'react';
import { Download, FileBarChart2 } from 'lucide-react';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { api } from '../api/client';
import { AppShell } from '../components/AppShell';
import { EmptyState } from '../components/EmptyState';
import type { ReliabilityReport } from '../types';

export const ReportsPage: React.FC = () => {
  const [period, setPeriod] = useState<'daily' | 'weekly'>('weekly');
  const [report, setReport] = useState<ReliabilityReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [downloading, setDownloading] = useState(false);
  const [error, setError] = useState('');

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await api.get<ReliabilityReport>(`/api/reports/summary?period=${period}`);
      setReport(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed loading report');
    } finally {
      setLoading(false);
    }
  }, [period]);

  useEffect(() => {
    load();
  }, [load]);

  const handleDownloadPdf = async () => {
    setDownloading(true);
    setError('');
    try {
      const blob = await api.downloadBlob(`/api/reports/pdf?period=${period}`);
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `cloudwatchdog-${period}-report.pdf`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'PDF download failed');
    } finally {
      setDownloading(false);
    }
  };

  return (
    <AppShell
      title="Reliability Reports"
      subtitle="Review daily and weekly uptime, downtime duration, latency, and export PDF summaries."
      actions={
        <div className="flex items-center gap-2">
          <div className="inline-flex rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 p-1">
            {(['daily', 'weekly'] as const).map((p) => (
              <button
                key={p}
                type="button"
                onClick={() => setPeriod(p)}
                className={`rounded-md px-3 py-1 text-xs font-semibold capitalize ${
                  period === p ? 'bg-brand-600 text-white' : 'text-slate-600 dark:text-slate-400'
                }`}
              >
                {p}
              </button>
            ))}
          </div>
          <button
            type="button"
            disabled={downloading}
            onClick={handleDownloadPdf}
            className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-brand-700 disabled:opacity-50"
          >
            <Download className="h-3.5 w-3.5" /> {downloading ? 'Generating PDF...' : 'Download PDF'}
          </button>
        </div>
      }
    >
      {error && (
        <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-4 text-sm text-rose-500">{error}</div>
      )}

      {loading ? (
        <div className="h-48 rounded-xl bg-slate-200/70 dark:bg-slate-900 animate-pulse" />
      ) : report && report.monitors.length === 0 ? (
        <EmptyState
          icon={FileBarChart2}
          title="No monitoring data in this window"
          description="Add a website or API monitor and run checks to generate daily and weekly reliability PDFs."
        />
      ) : (
        report && (
          <>
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
              <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5">
                <div className="text-xs text-slate-500">Overall Uptime</div>
                <div className="mt-1 text-2xl font-bold">{report.overall_uptime_percentage.toFixed(2)}%</div>
              </div>
              <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5">
                <div className="text-xs text-slate-500">Avg Response Time</div>
                <div className="mt-1 text-2xl font-bold font-mono">{report.average_response_time_ms.toFixed(1)} ms</div>
              </div>
              <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5">
                <div className="text-xs text-slate-500">Incidents</div>
                <div className="mt-1 text-2xl font-bold">{report.total_incidents}</div>
              </div>
              <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5">
                <div className="text-xs text-slate-500">Total Downtime</div>
                <div className="mt-1 text-2xl font-bold font-mono">{report.total_downtime_seconds} s</div>
              </div>
            </div>

            {report.daily_trends.length > 0 && (
              <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5">
                <h2 className="text-sm font-bold mb-4">Historical Availability Trend (%)</h2>
                <div className="h-56">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={report.daily_trends}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                      <XAxis dataKey="label" tick={{ fontSize: 11 }} />
                      <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Bar dataKey="uptime_pct" name="Uptime %" fill="#4f46e5" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            )}

            <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 dark:bg-slate-800/60 text-slate-500 uppercase">
                  <tr>
                    <th className="px-4 py-3">Monitor</th>
                    <th className="px-4 py-3">Type</th>
                    <th className="px-4 py-3">Uptime</th>
                    <th className="px-4 py-3">Checks</th>
                    <th className="px-4 py-3">Failed</th>
                    <th className="px-4 py-3">Avg Latency</th>
                    <th className="px-4 py-3">Incidents</th>
                    <th className="px-4 py-3">Downtime</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                  {report.monitors.map((row) => (
                    <tr key={row.monitor_id}>
                      <td className="px-4 py-3 font-semibold">{row.name}</td>
                      <td className="px-4 py-3 uppercase">{row.monitor_type}</td>
                      <td className="px-4 py-3 font-mono">{row.uptime_percentage.toFixed(2)}%</td>
                      <td className="px-4 py-3 font-mono">{row.total_checks}</td>
                      <td className="px-4 py-3 font-mono">{row.failed_checks}</td>
                      <td className="px-4 py-3 font-mono">{row.avg_response_time_ms.toFixed(1)} ms</td>
                      <td className="px-4 py-3 font-mono">{row.incidents_count}</td>
                      <td className="px-4 py-3 font-mono">{row.downtime_seconds}s</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )
      )}
    </AppShell>
  );
};
