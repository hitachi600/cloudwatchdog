import React from 'react';

interface StatusBadgeProps {
  status: string;
}

const STYLES: Record<string, string> = {
  UP: 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-400 border-emerald-500/30',
  OPERATIONAL: 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-400 border-emerald-500/30',
  VALID: 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-400 border-emerald-500/30',
  RESOLVED: 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-400 border-emerald-500/30',
  SENT: 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-400 border-emerald-500/30',
  DOWN: 'bg-rose-500/15 text-rose-600 dark:text-rose-400 border-rose-500/30',
  OUTAGE: 'bg-rose-500/15 text-rose-600 dark:text-rose-400 border-rose-500/30',
  EXPIRED: 'bg-rose-500/15 text-rose-600 dark:text-rose-400 border-rose-500/30',
  OPEN: 'bg-rose-500/15 text-rose-600 dark:text-rose-400 border-rose-500/30',
  FAILED: 'bg-rose-500/15 text-rose-600 dark:text-rose-400 border-rose-500/30',
  ERROR: 'bg-rose-500/15 text-rose-600 dark:text-rose-400 border-rose-500/30',
  DEGRADED: 'bg-amber-500/15 text-amber-600 dark:text-amber-400 border-amber-500/30',
  EXPIRING_SOON: 'bg-amber-500/15 text-amber-600 dark:text-amber-400 border-amber-500/30',
  UNKNOWN: 'bg-slate-500/15 text-slate-600 dark:text-slate-400 border-slate-500/30',
  SKIPPED: 'bg-slate-500/15 text-slate-600 dark:text-slate-400 border-slate-500/30',
  'N/A': 'bg-slate-500/15 text-slate-600 dark:text-slate-400 border-slate-500/30',
};

const DOT_COLORS: Record<string, string> = {
  UP: 'bg-emerald-500',
  OPERATIONAL: 'bg-emerald-500',
  VALID: 'bg-emerald-500',
  RESOLVED: 'bg-emerald-500',
  DOWN: 'bg-rose-500',
  OUTAGE: 'bg-rose-500',
  EXPIRED: 'bg-rose-500',
  OPEN: 'bg-rose-500',
  DEGRADED: 'bg-amber-500',
  EXPIRING_SOON: 'bg-amber-500',
};

export const StatusBadge: React.FC<StatusBadgeProps> = ({ status }) => {
  const cls = STYLES[status] || STYLES.UNKNOWN;
  const dot = DOT_COLORS[status];
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${cls}`}>
      {dot && <span className={`h-1.5 w-1.5 rounded-full ${dot}`} />}
      {status.replace('_', ' ')}
    </span>
  );
};
