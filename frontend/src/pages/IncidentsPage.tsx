import React, { useEffect, useState } from 'react';
import { AlertTriangle, BellRing } from 'lucide-react';
import { api } from '../api/client';
import { AppShell } from '../components/AppShell';
import { EmptyState } from '../components/EmptyState';
import { StatusBadge } from '../components/StatusBadge';
import type { AlertLog, Incident } from '../types';

export const IncidentsPage: React.FC = () => {
  const [tab, setTab] = useState<'incidents' | 'alerts'>('incidents');
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [alerts, setAlerts] = useState<AlertLog[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    Promise.all([api.get<Incident[]>('/api/incidents'), api.get<AlertLog[]>('/api/alerts')])
      .then(([incData, alertData]) => {
        setIncidents(incData);
        setAlerts(alertData);
      })
      .catch((err) => setError(err instanceof Error ? err.message : 'Failed loading incidents'))
      .finally(() => setLoading(false));
  }, []);

  return (
    <AppShell
      title="Incident Management"
      subtitle="Track downtime events, recovery durations, and deduplicated alert dispatches."
    >
      {error && (
        <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-4 text-sm text-rose-500">{error}</div>
      )}

      <div className="inline-flex rounded-lg border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-1">
        <button
          type="button"
          onClick={() => setTab('incidents')}
          className={`rounded-md px-4 py-1.5 text-xs font-semibold transition ${
            tab === 'incidents' ? 'bg-brand-600 text-white' : 'text-slate-600 dark:text-slate-400'
          }`}
        >
          Incidents ({incidents.length})
        </button>
        <button
          type="button"
          onClick={() => setTab('alerts')}
          className={`rounded-md px-4 py-1.5 text-xs font-semibold transition ${
            tab === 'alerts' ? 'bg-brand-600 text-white' : 'text-slate-600 dark:text-slate-400'
          }`}
        >
          Alert History ({alerts.length})
        </button>
      </div>

      {loading ? (
        <div className="h-40 rounded-xl bg-slate-200/70 dark:bg-slate-900 animate-pulse" />
      ) : tab === 'incidents' ? (
        incidents.length === 0 ? (
          <EmptyState
            icon={AlertTriangle}
            title="No incidents detected"
            description="When a monitored website or REST API fails a check, an incident is automatically opened and resolved on recovery."
          />
        ) : (
          <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 dark:bg-slate-800/60 text-slate-500 uppercase">
                <tr>
                  <th className="px-4 py-3">Monitor</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Cause</th>
                  <th className="px-4 py-3">Started</th>
                  <th className="px-4 py-3">Resolved</th>
                  <th className="px-4 py-3">Duration</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                {incidents.map((inc) => (
                  <tr key={inc.incident_id}>
                    <td className="px-4 py-3 font-semibold">{inc.monitor_name}</td>
                    <td className="px-4 py-3">
                      <StatusBadge status={inc.status} />
                    </td>
                    <td className="px-4 py-3 text-slate-500 max-w-xs truncate">{inc.cause}</td>
                    <td className="px-4 py-3 whitespace-nowrap">{new Date(inc.started_at).toLocaleString()}</td>
                    <td className="px-4 py-3 whitespace-nowrap">
                      {inc.resolved_at ? new Date(inc.resolved_at).toLocaleString() : 'Ongoing'}
                    </td>
                    <td className="px-4 py-3 font-mono">
                      {inc.duration_seconds != null ? `${inc.duration_seconds}s` : '--'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )
      ) : alerts.length === 0 ? (
        <EmptyState
          icon={BellRing}
          title="No alerts dispatched yet"
          description="Alerts are sent on DOWN transitions, recoveries, SSL expiry warnings, or when you trigger a test notification."
        />
      ) : (
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 dark:bg-slate-800/60 text-slate-500 uppercase">
              <tr>
                <th className="px-4 py-3">Time</th>
                <th className="px-4 py-3">Type</th>
                <th className="px-4 py-3">Monitor</th>
                <th className="px-4 py-3">Recipient</th>
                <th className="px-4 py-3">Subject</th>
                <th className="px-4 py-3">Delivery</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
              {alerts.map((a) => (
                <tr key={a.alert_id}>
                  <td className="px-4 py-3 whitespace-nowrap">{new Date(a.created_at).toLocaleString()}</td>
                  <td className="px-4 py-3 font-semibold">{a.alert_type}</td>
                  <td className="px-4 py-3">{a.monitor_name}</td>
                  <td className="px-4 py-3 font-mono">{a.recipient}</td>
                  <td className="px-4 py-3 max-w-xs truncate">{a.subject}</td>
                  <td className="px-4 py-3">
                    <StatusBadge status={a.delivery_status} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </AppShell>
  );
};
