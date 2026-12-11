import React, { useEffect, useState } from 'react';
import { Save, Send } from 'lucide-react';
import { api } from '../api/client';
import { AppShell } from '../components/AppShell';
import { useAuth } from '../context/AuthContext';

export const NotificationsPage: React.FC = () => {
  const { refreshProfile } = useAuth();
  const [alertEmail, setAlertEmail] = useState('');
  const [alertsEnabled, setAlertsEnabled] = useState(true);
  const [notifyOnDown, setNotifyOnDown] = useState(true);
  const [notifyOnRecovery, setNotifyOnRecovery] = useState(true);
  const [notifyOnSsl, setNotifyOnSsl] = useState(true);
  const [sslDaysInput, setSslDaysInput] = useState('30, 14, 7, 3, 1');
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [testing, setTesting] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    api
      .get<{
        alert_email: string;
        alerts_enabled: boolean;
        notify_on_down: boolean;
        notify_on_recovery: boolean;
        notify_on_ssl_expiry: boolean;
        ssl_alert_days: number[];
      }>('/api/notifications/settings')
      .then((s) => {
        setAlertEmail(s.alert_email);
        setAlertsEnabled(s.alerts_enabled);
        setNotifyOnDown(s.notify_on_down);
        setNotifyOnRecovery(s.notify_on_recovery);
        setNotifyOnSsl(s.notify_on_ssl_expiry);
        setSslDaysInput(s.ssl_alert_days.join(', '));
      })
      .catch((err) => setError(err instanceof Error ? err.message : 'Failed loading settings'))
      .finally(() => setLoading(false));
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setMessage('');
    setError('');
    const days = sslDaysInput
      .split(',')
      .map((s) => Number(s.trim()))
      .filter((n) => !Number.isNaN(n) && n >= 1 && n <= 90);
    try {
      await api.put('/api/notifications/settings', {
        alert_email: alertEmail,
        alerts_enabled: alertsEnabled,
        notify_on_down: notifyOnDown,
        notify_on_recovery: notifyOnRecovery,
        notify_on_ssl_expiry: notifyOnSsl,
        ssl_alert_days: days,
      });
      await refreshProfile();
      setMessage('Notification preferences updated.');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed updating settings');
    } finally {
      setSaving(false);
    }
  };

  const sendTest = async () => {
    setTesting(true);
    setMessage('');
    setError('');
    try {
      const res = await api.post<{ delivery_status: string; recipient: string }>('/api/notifications/test');
      setMessage(`Test notification ${res.delivery_status} to ${res.recipient}.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Test alert failed');
    } finally {
      setTesting(false);
    }
  };

  return (
    <AppShell
      title="Notification Settings"
      subtitle="Configure deduplicated downtime, recovery, and SSL expiration email alerts."
      actions={
        <button
          type="button"
          disabled={testing}
          onClick={sendTest}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 dark:border-slate-700 px-3.5 py-2 text-xs font-semibold hover:bg-slate-100 dark:hover:bg-slate-800 disabled:opacity-50"
        >
          <Send className="h-3.5 w-3.5" /> {testing ? 'Sending...' : 'Send Test Alert'}
        </button>
      }
    >
      {loading ? (
        <div className="h-48 rounded-xl bg-slate-200/70 dark:bg-slate-900 animate-pulse" />
      ) : (
        <form
          onSubmit={handleSave}
          className="max-w-2xl rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 space-y-5 shadow-sm"
        >
          {message && (
            <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-4 py-2.5 text-sm text-emerald-600 dark:text-emerald-400">
              {message}
            </div>
          )}
          {error && (
            <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-4 py-2.5 text-sm text-rose-500">
              {error}
            </div>
          )}

          <div>
            <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">Alert Email</label>
            <input
              type="email"
              required
              value={alertEmail}
              onChange={(e) => setAlertEmail(e.target.value)}
              className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 px-3 py-2 text-sm"
            />
          </div>

          <div className="space-y-3">
            {[
              { label: 'Enable Email Notifications', state: alertsEnabled, setter: setAlertsEnabled },
              { label: 'Notify when a website or API goes DOWN (deduplicated)', state: notifyOnDown, setter: setNotifyOnDown },
              { label: 'Notify on service RECOVERY', state: notifyOnRecovery, setter: setNotifyOnRecovery },
              { label: 'Notify before SSL certificate expiry', state: notifyOnSsl, setter: setNotifyOnSsl },
            ].map((row) => (
              <label
                key={row.label}
                className="flex items-center justify-between rounded-lg border border-slate-200 dark:border-slate-800 px-4 py-3 text-sm"
              >
                <span>{row.label}</span>
                <input
                  type="checkbox"
                  checked={row.state}
                  onChange={(e) => row.setter(e.target.checked)}
                  className="h-4 w-4 accent-brand-600"
                />
              </label>
            ))}
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">
              SSL Expiry Alert Thresholds (days remaining, comma-separated)
            </label>
            <input
              value={sslDaysInput}
              onChange={(e) => setSslDaysInput(e.target.value)}
              className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 px-3 py-2 text-sm font-mono"
            />
          </div>

          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center gap-2 rounded-lg bg-brand-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-50"
          >
            <Save className="h-4 w-4" /> {saving ? 'Saving...' : 'Save Preferences'}
          </button>
        </form>
      )}
    </AppShell>
  );
};
