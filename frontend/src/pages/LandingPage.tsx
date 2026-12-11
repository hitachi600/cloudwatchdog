import React from 'react';
import { Link } from 'react-router-dom';
import { Activity, ArrowRight, Bell, CheckCircle2, FileBarChart2, Lock, Radio, Server, ShieldCheck } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';

const FEATURES = [
  {
    icon: Activity,
    title: '5-Minute Website & API Checks',
    desc: 'Continuous HTTP status, latency, and keyword verification for customer storefronts and REST endpoints.',
  },
  {
    icon: Lock,
    title: 'Proactive SSL Expiry Guard',
    desc: 'Automated TLS handshake inspection alerts you at 30, 14, 7, 3, and 1 days before certificates expire.',
  },
  {
    icon: Bell,
    title: 'Deduplicated Incident Alerts',
    desc: 'Instant email notifications on downtime and recovery without spamming your inbox during ongoing outages.',
  },
  {
    icon: Radio,
    title: 'Branded Public Status Pages',
    desc: 'Share live operational status and incident updates with your users via public or private status URLs.',
  },
  {
    icon: FileBarChart2,
    title: 'PDF Reliability Reports',
    desc: 'Export daily and weekly uptime, downtime duration, and latency trends as stakeholder-ready PDFs.',
  },
  {
    icon: ShieldCheck,
    title: 'SSRF-Hardened Security',
    desc: 'DNS-validated IP blocking, encrypted API headers at rest, and strict tenant isolation built in.',
  },
];

export const LandingPage: React.FC = () => {
  const { customer } = useAuth();
  const { theme, toggleTheme } = useTheme();

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 text-slate-900 dark:text-slate-100">
      <header className="border-b border-slate-200 dark:border-slate-800/80 bg-white/80 dark:bg-slate-950/80 backdrop-blur sticky top-0 z-30">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between">
          <Link to="/" className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-brand-600 text-white">
              <Activity className="h-5 w-5" />
            </div>
            <span className="text-base font-bold tracking-tight">CloudWatchdog</span>
          </Link>
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={toggleTheme}
              className="rounded-lg border border-slate-200 dark:border-slate-800 px-3 py-1.5 text-xs font-medium hover:bg-slate-100 dark:hover:bg-slate-900"
            >
              {theme === 'dark' ? 'Light Mode' : 'Dark Mode'}
            </button>
            {customer ? (
              <Link
                to="/dashboard"
                className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700"
              >
                Open Dashboard <ArrowRight className="h-4 w-4" />
              </Link>
            ) : (
              <>
                <Link
                  to="/login"
                  className="rounded-lg px-3.5 py-2 text-sm font-medium text-slate-600 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white"
                >
                  Sign in
                </Link>
                <Link
                  to="/register"
                  className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700"
                >
                  Start Free Pilot <ArrowRight className="h-4 w-4" />
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      <section className="max-w-6xl mx-auto px-4 sm:px-6 pt-20 pb-16 text-center">
        <div className="inline-flex items-center gap-2 rounded-full border border-brand-500/30 bg-brand-500/10 px-3.5 py-1 text-xs font-semibold text-brand-600 dark:text-brand-400 mb-6">
          <Server className="h-3.5 w-3.5" /> Serverless Website & API Reliability Platform
        </div>
        <h1 className="text-4xl sm:text-6xl font-extrabold tracking-tight max-w-4xl mx-auto leading-tight">
          Know when your websites or APIs go down <span className="text-brand-600 dark:text-brand-400">before your customers do.</span>
        </h1>
        <p className="mt-6 text-base sm:text-lg text-slate-600 dark:text-slate-400 max-w-2xl mx-auto">
          CloudWatchdog gives small businesses, agencies, and SaaS teams automated 5-minute uptime checks, SSL expiry
          alerts, public status pages, and downloadable PDF reliability reports without enterprise pricing.
        </p>
        <div className="mt-9 flex flex-wrap items-center justify-center gap-4">
          <Link
            to={customer ? '/dashboard' : '/register'}
            className="inline-flex items-center gap-2 rounded-xl bg-brand-600 px-6 py-3 text-sm font-semibold text-white shadow-lg shadow-brand-600/20 hover:bg-brand-700 transition"
          >
            {customer ? 'Go to Dashboard' : 'Create Pilot Account'} <ArrowRight className="h-4 w-4" />
          </Link>
          <Link
            to="/login"
            className="inline-flex items-center gap-2 rounded-xl border border-slate-300 dark:border-slate-700 px-6 py-3 text-sm font-semibold hover:bg-slate-100 dark:hover:bg-slate-900 transition"
          >
            Sign in to Console
          </Link>
        </div>

        <div className="mt-10 flex flex-wrap items-center justify-center gap-6 text-xs font-medium text-slate-500 dark:text-slate-400">
          <span className="inline-flex items-center gap-1.5">
            <CheckCircle2 className="h-4 w-4 text-emerald-500" /> 5-minute check intervals
          </span>
          <span className="inline-flex items-center gap-1.5">
            <CheckCircle2 className="h-4 w-4 text-emerald-500" /> Encrypted API auth headers
          </span>
          <span className="inline-flex items-center gap-1.5">
            <CheckCircle2 className="h-4 w-4 text-emerald-500" /> Built for AWS Serverless (ap-south-1)
          </span>
        </div>
      </section>

      <section className="max-w-6xl mx-auto px-4 sm:px-6 pb-24">
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
          {FEATURES.map(({ icon: Icon, title, desc }) => (
            <div
              key={title}
              className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-6 shadow-sm"
            >
              <div className="mb-4 flex h-10 w-10 items-center justify-center rounded-xl bg-brand-600/10 text-brand-600 dark:text-brand-400">
                <Icon className="h-5 w-5" />
              </div>
              <h3 className="text-base font-bold text-slate-900 dark:text-white">{title}</h3>
              <p className="mt-2 text-sm text-slate-600 dark:text-slate-400 leading-relaxed">{desc}</p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
};
