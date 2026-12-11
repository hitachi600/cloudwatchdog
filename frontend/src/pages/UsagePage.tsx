import React, { useEffect, useState } from 'react';
import { Cpu, Database, ShieldCheck } from 'lucide-react';
import { api } from '../api/client';
import { AppShell } from '../components/AppShell';
import type { UsageInfo } from '../types';

export const UsagePage: React.FC = () => {
  const [usage, setUsage] = useState<UsageInfo | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    api
      .get<UsageInfo>('/api/dashboard/usage')
      .then(setUsage)
      .catch((err) => setError(err instanceof Error ? err.message : 'Failed loading usage'))
      .finally(() => setLoading(false));
  }, []);

  const pct = usage ? Math.min(100, Math.round((usage.monitors_used / usage.monitors_limit) * 100)) : 0;

  return (
    <AppShell
      title="Subscription & Usage"
      subtitle="Pilot quota, check frequency, retention policy, and serverless cost guardrails."
    >
      {error && (
        <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-4 text-sm text-rose-500">{error}</div>
      )}

      {loading ? (
        <div className="h-48 rounded-xl bg-slate-200/70 dark:bg-slate-900 animate-pulse" />
      ) : (
        usage && (
          <div className="space-y-6 max-w-3xl">
            <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 shadow-sm space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <span className="text-xs font-semibold uppercase text-brand-600 dark:text-brand-400">Active Plan</span>
                  <h2 className="text-2xl font-bold mt-1">{usage.plan_name}</h2>
                </div>
                <span className="rounded-full bg-emerald-500/15 text-emerald-600 dark:text-emerald-400 px-3 py-1 text-xs font-semibold">
                  Active Pilot
                </span>
              </div>

              <div>
                <div className="flex justify-between text-xs font-medium mb-1.5">
                  <span>Monitors Used</span>
                  <span className="font-mono">
                    {usage.monitors_used} / {usage.monitors_limit}
                  </span>
                </div>
                <div className="h-2.5 w-full rounded-full bg-slate-200 dark:bg-slate-800 overflow-hidden">
                  <div className="h-full bg-brand-600 transition-all" style={{ width: `${pct}%` }} />
                </div>
              </div>
            </div>

            <div className="grid sm:grid-cols-3 gap-4">
              <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5">
                <Cpu className="h-5 w-5 text-brand-500 mb-2" />
                <div className="text-xs text-slate-500">Check Interval</div>
                <div className="text-lg font-bold mt-0.5">{usage.check_interval_seconds / 60} minutes</div>
              </div>
              <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5">
                <Database className="h-5 w-5 text-indigo-500 mb-2" />
                <div className="text-xs text-slate-500">DynamoDB TTL Retention</div>
                <div className="text-lg font-bold mt-0.5">{usage.history_retention_days} days</div>
              </div>
              <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5">
                <ShieldCheck className="h-5 w-5 text-emerald-500 mb-2" />
                <div className="text-xs text-slate-500">Target AWS Region</div>
                <div className="text-lg font-bold font-mono mt-0.5">{usage.aws_region}</div>
              </div>
            </div>

            <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 text-sm">
              <div className="font-bold">Cost-First Serverless Footprint</div>
              <p className="mt-1 text-slate-500 text-xs">{usage.estimated_monthly_footprint}</p>
            </div>
          </div>
        )
      )}
    </AppShell>
  );
};
