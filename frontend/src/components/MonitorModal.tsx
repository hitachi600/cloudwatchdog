import React, { useState } from 'react';
import { Plus, Trash2, X } from 'lucide-react';
import { api } from '../api/client';
import type { HttpMethod, Monitor, MonitorType } from '../types';

interface MonitorModalProps {
  defaultType: MonitorType;
  initial?: Monitor | null;
  onClose: () => void;
  onSaved: (monitor: Monitor) => void;
}

export const MonitorModal: React.FC<MonitorModalProps> = ({ defaultType, initial, onClose, onSaved }) => {
  const isEdit = Boolean(initial);
  const [name, setName] = useState(initial?.name || '');
  const [monitorType, setMonitorType] = useState<MonitorType>(initial?.monitor_type || defaultType);
  const [url, setUrl] = useState(initial?.url || 'https://');
  const [method, setMethod] = useState<HttpMethod>(initial?.method || 'GET');
  const [expectedStatus, setExpectedStatus] = useState(initial?.expected_status_code || 200);
  const [timeoutSec, setTimeoutSec] = useState(initial?.timeout_seconds || 8);
  const [keyword, setKeyword] = useState(initial?.expected_keyword || '');
  const [checkSsl, setCheckSsl] = useState(initial?.check_ssl ?? true);
  const [isActive, setIsActive] = useState(initial?.is_active ?? true);
  const [requestBody, setRequestBody] = useState('');
  const [headerRows, setHeaderRows] = useState<Array<{ key: string; value: string }>>([]);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  const addHeaderRow = () => {
    if (headerRows.length < 15) {
      setHeaderRows([...headerRows, { key: '', value: '' }]);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);

    const headers: Record<string, string> = {};
    for (const row of headerRows) {
      if (row.key.trim()) {
        headers[row.key.trim()] = row.value;
      }
    }

    try {
      let saved: Monitor;
      if (isEdit && initial) {
        saved = await api.put<Monitor>(`/api/monitors/${initial.monitor_id}`, {
          name,
          url,
          method: monitorType === 'website' ? 'GET' : method,
          ...(headerRows.length > 0 ? { headers } : {}),
          ...(method === 'POST' && requestBody ? { request_body: requestBody } : {}),
          expected_status_code: Number(expectedStatus),
          timeout_seconds: Number(timeoutSec),
          expected_keyword: keyword || null,
          check_ssl: checkSsl,
          is_active: isActive,
        });
      } else {
        saved = await api.post<Monitor>('/api/monitors', {
          name,
          monitor_type: monitorType,
          url,
          method: monitorType === 'website' ? 'GET' : method,
          headers,
          request_body: method === 'POST' && requestBody ? requestBody : null,
          expected_status_code: Number(expectedStatus),
          timeout_seconds: Number(timeoutSec),
          expected_keyword: keyword || null,
          check_ssl: checkSsl,
          is_active: isActive,
        });
      }
      onSaved(saved);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed saving monitor');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/70 backdrop-blur-sm p-4">
      <div className="w-full max-w-xl rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-2xl overflow-hidden">
        <div className="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 px-6 py-4">
          <h2 className="text-lg font-bold text-slate-900 dark:text-white">
            {isEdit ? 'Edit Monitor' : `Add ${monitorType === 'api' ? 'API' : 'Website'} Monitor`}
          </h2>
          <button type="button" onClick={onClose} className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200">
            <X className="h-5 w-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-6 space-y-4 max-h-[80vh] overflow-y-auto">
          {error && (
            <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-4 py-2.5 text-sm text-rose-600 dark:text-rose-400">
              {error}
            </div>
          )}

          {!isEdit && (
            <div className="grid grid-cols-2 gap-2 rounded-lg bg-slate-100 dark:bg-slate-800 p-1">
              {(['website', 'api'] as MonitorType[]).map((t) => (
                <button
                  key={t}
                  type="button"
                  onClick={() => setMonitorType(t)}
                  className={`rounded-md py-1.5 text-xs font-semibold transition ${
                    monitorType === t
                      ? 'bg-white dark:bg-slate-900 text-slate-900 dark:text-white shadow-sm'
                      : 'text-slate-500 dark:text-slate-400'
                  }`}
                >
                  {t === 'website' ? 'Website (HTTP/S)' : 'REST API Endpoint'}
                </button>
              ))}
            </div>
          )}

          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">Monitor Name</label>
              <input
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g., Production Storefront"
                className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">
                Expected HTTP Status
              </label>
              <input
                type="number"
                min={100}
                max={599}
                required
                value={expectedStatus}
                onChange={(e) => setExpectedStatus(Number(e.target.value))}
                className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">Target URL</label>
            <input
              required
              type="url"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              placeholder="https://example.com/health"
              className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 px-3 py-2 text-sm font-mono focus:border-brand-500 focus:outline-none"
            />
            <p className="mt-1 text-[11px] text-slate-500">
              Public http:// or https:// endpoints only. Localhost, private IPs, and cloud metadata endpoints are blocked.
            </p>
          </div>

          <div className="grid sm:grid-cols-2 gap-4">
            {monitorType === 'api' && (
              <div>
                <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">HTTP Method</label>
                <select
                  value={method}
                  onChange={(e) => setMethod(e.target.value as HttpMethod)}
                  className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none"
                >
                  <option value="GET">GET</option>
                  <option value="POST">POST</option>
                </select>
              </div>
            )}

            <div>
              <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">
                Timeout ({timeoutSec}s)
              </label>
              <input
                type="range"
                min={1}
                max={10}
                value={timeoutSec}
                onChange={(e) => setTimeoutSec(Number(e.target.value))}
                className="w-full accent-brand-600 mt-2"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">
              Expected Body Keyword (optional)
            </label>
            <input
              value={keyword}
              onChange={(e) => setKeyword(e.target.value)}
              placeholder='e.g., "status":"ok"'
              className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none"
            />
          </div>

          {monitorType === 'api' && (
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <label className="text-xs font-semibold text-slate-600 dark:text-slate-300">
                  Request Headers (encrypted at rest)
                </label>
                <button
                  type="button"
                  onClick={addHeaderRow}
                  className="inline-flex items-center gap-1 text-xs font-medium text-brand-600 dark:text-brand-400 hover:underline"
                >
                  <Plus className="h-3.5 w-3.5" /> Add header
                </button>
              </div>
              {isEdit && initial && Object.keys(initial.masked_headers).length > 0 && headerRows.length === 0 && (
                <p className="text-[11px] text-slate-500">
                  Existing encrypted headers are preserved unless you add new headers here.
                </p>
              )}
              {headerRows.map((row, idx) => (
                <div key={idx} className="flex gap-2">
                  <input
                    placeholder="Header (e.g., Authorization)"
                    value={row.key}
                    onChange={(e) => {
                      const next = [...headerRows];
                      next[idx].key = e.target.value;
                      setHeaderRows(next);
                    }}
                    className="w-1/2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 px-2.5 py-1.5 text-xs font-mono"
                  />
                  <input
                    type="password"
                    placeholder="Value"
                    value={row.value}
                    onChange={(e) => {
                      const next = [...headerRows];
                      next[idx].value = e.target.value;
                      setHeaderRows(next);
                    }}
                    className="w-1/2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 px-2.5 py-1.5 text-xs font-mono"
                  />
                  <button
                    type="button"
                    onClick={() => setHeaderRows(headerRows.filter((_, i) => i !== idx))}
                    className="text-slate-400 hover:text-rose-500"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              ))}

              {method === 'POST' && (
                <div>
                  <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">
                    POST Request Body (JSON)
                  </label>
                  <textarea
                    rows={3}
                    value={requestBody}
                    onChange={(e) => setRequestBody(e.target.value)}
                    placeholder='{"ping": true}'
                    className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 px-3 py-2 text-xs font-mono"
                  />
                </div>
              )}
            </div>
          )}

          <div className="flex items-center gap-6 pt-1">
            <label className="inline-flex items-center gap-2 text-xs font-medium text-slate-700 dark:text-slate-300">
              <input type="checkbox" checked={checkSsl} onChange={(e) => setCheckSsl(e.target.checked)} className="rounded" />
              Monitor SSL Certificate
            </label>
            <label className="inline-flex items-center gap-2 text-xs font-medium text-slate-700 dark:text-slate-300">
              <input type="checkbox" checked={isActive} onChange={(e) => setIsActive(e.target.checked)} className="rounded" />
              Active (5-min schedule)
            </label>
          </div>

          <div className="flex justify-end gap-3 pt-3 border-t border-slate-200 dark:border-slate-800">
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg border border-slate-300 dark:border-slate-700 px-4 py-2 text-sm font-medium text-slate-700 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="rounded-lg bg-brand-600 px-5 py-2 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-50"
            >
              {submitting ? 'Saving...' : isEdit ? 'Save Changes' : 'Create Monitor'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
