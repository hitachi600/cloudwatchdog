import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ExternalLink, Eye, EyeOff, Save } from 'lucide-react';
import { api } from '../api/client';
import { AppShell } from '../components/AppShell';
import { useAuth } from '../context/AuthContext';

export const StatusPagesPage: React.FC = () => {
  const { refreshProfile } = useAuth();
  const [slug, setSlug] = useState('');
  const [isPublic, setIsPublic] = useState(true);
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    api
      .get<{
        status_page_slug: string;
        status_page_public: boolean;
        status_page_title: string;
        status_page_description: string;
      }>('/api/status-pages/settings')
      .then((s) => {
        setSlug(s.status_page_slug);
        setIsPublic(s.status_page_public);
        setTitle(s.status_page_title);
        setDescription(s.status_page_description);
      })
      .catch((err) => setError(err instanceof Error ? err.message : 'Failed loading settings'))
      .finally(() => setLoading(false));
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setMessage('');
    setError('');
    try {
      await api.put('/api/status-pages/settings', {
        status_page_slug: slug,
        status_page_public: isPublic,
        status_page_title: title,
        status_page_description: description,
      });
      await refreshProfile();
      setMessage('Status page settings saved.');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed saving settings');
    } finally {
      setSaving(false);
    }
  };

  const publicUrl = `${window.location.origin}/status/${slug}`;

  return (
    <AppShell
      title="Public Status Pages"
      subtitle="Publish a live availability page for your customers or keep it restricted to private mode."
      actions={
        slug && (
          <Link
            to={`/status/${slug}`}
            target="_blank"
            className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-brand-700"
          >
            Open Status Page <ExternalLink className="h-3.5 w-3.5" />
          </Link>
        )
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
            <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">
              Status Page URL Slug
            </label>
            <input
              required
              pattern="^[a-z0-9-]+$"
              value={slug}
              onChange={(e) => setSlug(e.target.value.toLowerCase())}
              className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 px-3 py-2 text-sm font-mono"
            />
            <p className="mt-1 text-xs text-slate-500">
              Shareable link: <span className="font-mono">{publicUrl}</span>
            </p>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">Page Title</label>
            <input
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 px-3 py-2 text-sm"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">Description</label>
            <textarea
              rows={3}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 px-3 py-2 text-sm"
            />
          </div>

          <div className="flex items-center justify-between rounded-xl border border-slate-200 dark:border-slate-800 p-4">
            <div className="flex items-center gap-3">
              {isPublic ? <Eye className="h-5 w-5 text-emerald-500" /> : <EyeOff className="h-5 w-5 text-slate-400" />}
              <div>
                <div className="text-sm font-semibold">Visibility: {isPublic ? 'Public' : 'Private'}</div>
                <div className="text-xs text-slate-500">
                  {isPublic
                    ? 'Anyone with your status URL can view operational service telemetry.'
                    : 'Public visitors receive a private access notice.'}
                </div>
              </div>
            </div>
            <button
              type="button"
              onClick={() => setIsPublic(!isPublic)}
              className={`rounded-lg px-3.5 py-1.5 text-xs font-semibold ${
                isPublic
                  ? 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-400'
                  : 'bg-slate-200 dark:bg-slate-800 text-slate-600 dark:text-slate-300'
              }`}
            >
              {isPublic ? 'Public Enabled' : 'Private'}
            </button>
          </div>

          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center gap-2 rounded-lg bg-brand-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-50"
          >
            <Save className="h-4 w-4" /> {saving ? 'Saving...' : 'Save Configuration'}
          </button>
        </form>
      )}
    </AppShell>
  );
};
