import React, { useEffect, useState } from 'react';
import { BarChart3, Clock, FileBarChart2 } from 'lucide-react';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import api from '../services/api';

export default function AnalyticsPage() {
  const [windowMode, setWindowMode] = useState('weekly');
  const [summary, setSummary] = useState(null);
  const [timeline, setTimeline] = useState([]);

  useEffect(() => {
    Promise.all([
      api.get('/api/analytics/reports/summary', { params: { window: windowMode } }),
      api.get('/api/analytics/timeline?limit=40'),
    ])
      .then(([sRes, tRes]) => {
        setSummary(sRes.data);
        setTimeline(tRes.data || []);
      })
      .catch(console.error);
  }, [windowMode]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-xl font-bold tracking-wide text-white">Security Analytics & Activity Timeline</h1>
          <p className="text-xs font-mono text-slate-400">
            Daily & weekly operational summaries generated from recorded security events
          </p>
        </div>

        <div className="flex gap-2">
          {['daily', 'weekly'].map((w) => (
            <button
              key={w}
              onClick={() => setWindowMode(w)}
              className={`rounded-lg border px-3.5 py-1.5 text-xs font-mono uppercase ${
                windowMode === w
                  ? 'border-cyan-500/40 bg-cyan-500/15 text-cyan-300'
                  : 'border-slate-800 bg-[#0d1420] text-slate-400'
              }`}
            >
              {w} Report
            </button>
          ))}
        </div>
      </div>

      {/* Report Summary KPIs */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <div className="tactical-panel rounded-xl p-4">
          <div className="text-[11px] font-mono uppercase text-slate-400">Total Events ({windowMode})</div>
          <div className="mt-2 text-3xl font-bold font-mono text-white">{summary?.total_events ?? 0}</div>
        </div>
        <div className="tactical-panel rounded-xl p-4">
          <div className="text-[11px] font-mono uppercase text-slate-400">Open / Unresolved</div>
          <div className="mt-2 text-3xl font-bold font-mono text-amber-300">{summary?.open_events ?? 0}</div>
        </div>
        <div className="tactical-panel rounded-xl p-4">
          <div className="text-[11px] font-mono uppercase text-slate-400">Resolved Incidents</div>
          <div className="mt-2 text-3xl font-bold font-mono text-emerald-300">{summary?.resolved_events ?? 0}</div>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        {/* Events by Type Chart */}
        <div className="tactical-panel rounded-xl p-5 xl:col-span-6">
          <div className="mb-4 flex items-center gap-2">
            <BarChart3 className="h-4 w-4 text-cyan-400" />
            <h2 className="text-sm font-bold uppercase tracking-wider text-white">Detections by Category</h2>
          </div>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={summary?.by_type || []} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis type="number" stroke="#64748b" tick={{ fontSize: 11 }} allowDecimals={false} />
                <YAxis type="category" dataKey="type" width={140} stroke="#94a3b8" tick={{ fontSize: 10 }} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0c1119',
                    border: '1px solid rgba(34,211,238,0.3)',
                    borderRadius: '8px',
                    fontSize: '12px',
                  }}
                />
                <Bar dataKey="count" fill="#0ea5e9" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Chronological Security Activity Timeline */}
        <div className="tactical-panel rounded-xl p-5 xl:col-span-6">
          <div className="mb-4 flex items-center gap-2">
            <Clock className="h-4 w-4 text-cyan-400" />
            <h2 className="text-sm font-bold uppercase tracking-wider text-white">Chronological Activity Timeline</h2>
          </div>
          <div className="max-h-72 space-y-3 overflow-y-auto pr-2">
            {timeline.length === 0 ? (
              <div className="flex h-40 flex-col items-center justify-center text-slate-500">
                <FileBarChart2 className="mb-2 h-8 w-8 opacity-30" />
                <p className="text-xs font-mono">No timeline entries recorded yet.</p>
              </div>
            ) : (
              timeline.map((item) => (
                <div key={item.id} className="relative border-l-2 border-cyan-500/30 pl-4 pb-2">
                  <span className="absolute -left-[5px] top-1.5 h-2 w-2 rounded-full bg-cyan-400" />
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-semibold text-slate-100">{item.title}</span>
                    <span className="font-mono text-[10px] text-slate-500">
                      {new Date(item.timestamp).toLocaleString()}
                    </span>
                  </div>
                  <p className="mt-0.5 text-xs text-slate-400">{item.subtitle}</p>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
