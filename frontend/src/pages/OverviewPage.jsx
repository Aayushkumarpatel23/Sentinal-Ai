import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  AlertTriangle,
  Camera,
  Cpu,
  Eye,
  ShieldAlert,
  Siren,
  UserCheck,
  UserX,
} from 'lucide-react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import StatCard from '../components/StatCard';
import { useSocket } from '../context/SocketContext';
import api from '../services/api';

export default function OverviewPage() {
  const { framesByCamera } = useSocket();
  const [period, setPeriod] = useState('today');
  const [customStart, setCustomStart] = useState('');
  const [customEnd, setCustomEnd] = useState('');
  const [metrics, setMetrics] = useState(null);
  const [health, setHealth] = useState(null);
  const [cameras, setCameras] = useState([]);

  const fetchOverview = async () => {
    try {
      const params = { period };
      if (period === 'custom' && customStart) {
        params.start_date = customStart;
        if (customEnd) params.end_date = customEnd;
      }
      const [mRes, hRes, cRes] = await Promise.all([
        api.get('/api/analytics/dashboard', { params }),
        api.get('/api/system/health'),
        api.get('/api/cameras'),
      ]);
      setMetrics(mRes.data);
      setHealth(hRes.data);
      setCameras(cRes.data || []);
    } catch (err) {
      console.error('Overview load failed:', err);
    }
  };

  useEffect(() => {
    fetchOverview();
    const timer = setInterval(fetchOverview, 12000);
    return () => clearInterval(timer);
  }, [period, customStart, customEnd]);

  const primaryCam = cameras[0];
  const liveFrame = primaryCam ? framesByCamera[primaryCam.id] : null;

  return (
    <div className="space-y-6">
      {/* Header + Date Range Filters */}
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-xl font-bold tracking-wide text-white">Security Operations Overview</h1>
          <p className="text-xs font-mono text-slate-400">
            Real-time telemetry & threat intelligence computed from persisted database records
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {[
            { id: 'today', label: 'Today' },
            { id: '7d', label: 'Last 7 Days' },
            { id: '30d', label: 'Last 30 Days' },
            { id: 'custom', label: 'Custom' },
          ].map((f) => (
            <button
              key={f.id}
              onClick={() => setPeriod(f.id)}
              className={`rounded-lg border px-3 py-1.5 text-xs font-mono transition ${
                period === f.id
                  ? 'border-cyan-500/40 bg-cyan-500/15 text-cyan-300'
                  : 'border-slate-800 bg-[#0d1420] text-slate-400 hover:text-white'
              }`}
            >
              {f.label}
            </button>
          ))}
          {period === 'custom' && (
            <div className="flex items-center gap-2">
              <input
                type="date"
                value={customStart}
                onChange={(e) => setCustomStart(e.target.value)}
                className="rounded-lg border border-slate-700 bg-[#0d1420] px-2.5 py-1 text-xs text-slate-200"
              />
              <input
                type="date"
                value={customEnd}
                onChange={(e) => setCustomEnd(e.target.value)}
                className="rounded-lg border border-slate-700 bg-[#0d1420] px-2.5 py-1 text-xs text-slate-200"
              />
            </div>
          )}
        </div>
      </div>

      {/* Primary KPI Grid */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          title="Optical Sensors"
          value={`${metrics?.active_cameras ?? 0} / ${metrics?.total_cameras ?? 0}`}
          subtitle="Active vs Total Cameras"
          icon={Camera}
          accent="cyan"
        />
        <StatCard
          title="Known Persons Detected"
          value={metrics?.known_persons_detected ?? 0}
          subtitle={`${metrics?.registered_persons ?? 0} registered profiles`}
          icon={UserCheck}
          accent="emerald"
        />
        <StatCard
          title="Unknown / Intrusions"
          value={`${metrics?.unknown_persons_detected ?? 0} / ${metrics?.intrusion_alerts ?? 0}`}
          subtitle="Unidentified & Zone Breaches"
          icon={UserX}
          accent="amber"
        />
        <StatCard
          title="Weapon & Critical Alerts"
          value={metrics?.weapon_alerts ?? 0}
          subtitle={`Total Incidents Today: ${metrics?.total_incidents_today ?? 0}`}
          icon={Siren}
          accent="crimson"
        />
      </div>

      {/* Secondary KPI Row */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <StatCard
          title="Suspicious Activity"
          value={metrics?.suspicious_activity_alerts ?? 0}
          subtitle="Falls, Fighting, Loitering, Crowd"
          icon={AlertTriangle}
          accent="amber"
        />
        <StatCard
          title="System CPU / RAM"
          value={health ? `${health.cpu_percent}% / ${health.ram_percent}%` : '—'}
          subtitle={health ? `${health.ram_used_gb} GB of ${health.ram_total_gb} GB RAM` : 'Polling telemetry...'}
          icon={Cpu}
          accent="blue"
        />
        <StatCard
          title="Unacknowledged Alerts"
          value={metrics?.unacknowledged_alerts ?? 0}
          subtitle={`SMS Gateway: ${health?.sms_gateway?.toUpperCase() || 'CHECKING'}`}
          icon={ShieldAlert}
          accent={metrics?.unacknowledged_alerts > 0 ? 'crimson' : 'cyan'}
        />
      </div>

      {/* Live Preview + Activity Analytics Chart */}
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        {/* Live Camera Preview */}
        <div className="tactical-panel-cyan flex flex-col rounded-xl p-4 xl:col-span-5">
          <div className="mb-3 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Eye className="h-4 w-4 text-cyan-400" />
              <h2 className="text-sm font-bold uppercase tracking-wider text-white">Live Camera Preview</h2>
            </div>
            <Link
              to="/surveillance"
              className="rounded-md border border-cyan-500/30 bg-cyan-500/10 px-2.5 py-1 text-xs font-mono text-cyan-300 hover:bg-cyan-500/20"
            >
              Open Full Console →
            </Link>
          </div>

          <div className="relative flex aspect-video items-center justify-center overflow-hidden rounded-lg border border-slate-800 bg-[#05070b]">
            {liveFrame?.frame_b64 ? (
              <>
                <img
                  src={`data:image/jpeg;base64,${liveFrame.frame_b64}`}
                  alt="Live Preview"
                  className="h-full w-full object-cover"
                />
                <div className="absolute left-3 top-3 flex items-center gap-2 rounded bg-black/70 px-2.5 py-1 text-[11px] font-mono text-cyan-300">
                  <span className="h-2 w-2 animate-pulse rounded-full bg-emerald-400" />
                  <span>{liveFrame.fps} FPS</span>
                  <span className="text-slate-400">|</span>
                  <span>{liveFrame.inference_ms}ms AI</span>
                </div>
              </>
            ) : (
              <div className="text-center text-slate-500">
                <Camera className="mx-auto mb-2 h-9 w-9 opacity-40" />
                <p className="text-xs font-mono">Camera feed offline</p>
                <Link to="/surveillance" className="mt-2 inline-block text-xs text-cyan-400 hover:underline">
                  Start Laptop Webcam in Surveillance →
                </Link>
              </div>
            )}
          </div>

          {/* AI Engine Status Pills */}
          <div className="mt-4 grid grid-cols-2 gap-2 text-[11px] font-mono">
            {health?.ai_engine?.models &&
              Object.entries(health.ai_engine.models).map(([key, info]) => (
                <div
                  key={key}
                  className="flex items-center justify-between rounded-lg border border-slate-800 bg-[#0b111b] px-2.5 py-2"
                >
                  <span className="truncate text-slate-300">{key.replace('_', ' ')}</span>
                  <span className={info.loaded ? 'text-emerald-400' : 'text-amber-400'}>
                    {info.loaded ? 'READY' : 'LOADING'}
                  </span>
                </div>
              ))}
          </div>
        </div>

        {/* Detection Analytics Timeline Chart */}
        <div className="tactical-panel flex flex-col rounded-xl p-4 xl:col-span-7">
          <div className="mb-4 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Activity className="h-4 w-4 text-cyan-400" />
              <h2 className="text-sm font-bold uppercase tracking-wider text-white">Detection Analytics Timeline</h2>
            </div>
            <span className="text-xs font-mono text-slate-400">Period: {period.toUpperCase()}</span>
          </div>

          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={metrics?.timeline_series || []}>
                <defs>
                  <linearGradient id="gIntrusion" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#ef4444" stopOpacity={0.35} />
                    <stop offset="95%" stopColor="#ef4444" stopOpacity={0} />
                  </linearGradient>
                  <linearGradient id="gActivity" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#22d3ee" stopOpacity={0.35} />
                    <stop offset="95%" stopColor="#22d3ee" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="bucket" stroke="#64748b" tick={{ fontSize: 11 }} />
                <YAxis stroke="#64748b" tick={{ fontSize: 11 }} allowDecimals={false} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0c1119',
                    border: '1px solid rgba(34,211,238,0.3)',
                    borderRadius: '8px',
                    fontSize: '12px',
                  }}
                />
                <Area type="monotone" dataKey="intrusions" name="Intrusions" stroke="#ef4444" fill="url(#gIntrusion)" />
                <Area type="monotone" dataKey="weapons" name="Weapons" stroke="#f97316" fillOpacity={0.15} fill="#f97316" />
                <Area type="monotone" dataKey="activity" name="Activity" stroke="#22d3ee" fill="url(#gActivity)" />
                <Area type="monotone" dataKey="known" name="Known Faces" stroke="#10b981" fillOpacity={0.1} fill="#10b981" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Recent Security Events + Severity Distribution */}
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        <div className="tactical-panel rounded-xl p-4 xl:col-span-8">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-sm font-bold uppercase tracking-wider text-white">Recent Security Events</h2>
            <Link to="/events" className="text-xs font-mono text-cyan-400 hover:underline">
              View All Incidents →
            </Link>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-800 font-mono uppercase text-slate-400">
                  <th className="py-2.5 pr-3">Event</th>
                  <th className="py-2.5 pr-3">Severity</th>
                  <th className="py-2.5 pr-3">Confidence</th>
                  <th className="py-2.5 pr-3">Status</th>
                  <th className="py-2.5">Timestamp</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {(metrics?.recent_events || []).length === 0 ? (
                  <tr>
                    <td colSpan={5} className="py-8 text-center font-mono text-slate-500">
                      No recorded detection events in selected period.
                    </td>
                  </tr>
                ) : (
                  metrics.recent_events.map((ev) => (
                    <tr key={ev.id} className="hover:bg-slate-800/30">
                      <td className="py-2.5 pr-3 font-medium text-slate-200">{ev.label}</td>
                      <td className="py-2.5 pr-3">
                        <span
                          className={`rounded px-2 py-0.5 font-mono text-[10px] ${
                            ev.severity === 'CRITICAL'
                              ? 'bg-red-500/20 text-red-300'
                              : ev.severity === 'HIGH'
                                ? 'bg-orange-500/20 text-orange-300'
                                : ev.severity === 'MEDIUM'
                                  ? 'bg-amber-500/20 text-amber-300'
                                  : 'bg-cyan-500/15 text-cyan-300'
                          }`}
                        >
                          {ev.severity}
                        </span>
                      </td>
                      <td className="py-2.5 pr-3 font-mono text-slate-300">{(ev.confidence * 100).toFixed(0)}%</td>
                      <td className="py-2.5 pr-3 font-mono text-slate-400">{ev.status}</td>
                      <td className="py-2.5 font-mono text-slate-500">
                        {new Date(ev.created_at).toLocaleString()}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>

        <div className="tactical-panel rounded-xl p-4 xl:col-span-4">
          <h2 className="mb-4 text-sm font-bold uppercase tracking-wider text-white">Severity Distribution</h2>
          <div className="h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={metrics?.severity_breakdown || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="name" stroke="#64748b" tick={{ fontSize: 11 }} />
                <YAxis stroke="#64748b" tick={{ fontSize: 11 }} allowDecimals={false} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0c1119',
                    border: '1px solid rgba(34,211,238,0.3)',
                    borderRadius: '8px',
                    fontSize: '12px',
                  }}
                />
                <Bar dataKey="value" fill="#22d3ee" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
}
