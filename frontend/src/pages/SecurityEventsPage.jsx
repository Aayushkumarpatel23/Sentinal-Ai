import React, { useEffect, useState } from 'react';
import { CheckCircle2, Download, Eye, FileSpreadsheet, FileText, Search, ShieldAlert, Trash2, X } from 'lucide-react';
import api from '../services/api';

export default function SecurityEventsPage() {
  const [events, setEvents] = useState([]);
  const [search, setSearch] = useState('');
  const [severity, setSeverity] = useState('ALL');
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [startDate, setStartDate] = useState('');
  const [selectedEvent, setSelectedEvent] = useState(null);

  const loadEvents = async () => {
    try {
      const params = {};
      if (search) params.search = search;
      if (severity !== 'ALL') params.severity = severity;
      if (statusFilter !== 'ALL') params.status = statusFilter;
      if (startDate) params.start_date = startDate;
      const res = await api.get('/api/events', { params });
      setEvents(res.data || []);
    } catch (err) {
      console.error(err);
    }
  };

  useEffect(() => {
    loadEvents();
  }, [search, severity, statusFilter, startDate]);

  const updateStatus = async (id, nextStatus) => {
    await api.patch(`/api/events/${id}/status`, { status: nextStatus });
    await loadEvents();
    if (selectedEvent?.id === id) {
      setSelectedEvent((prev) => ({ ...prev, status: nextStatus }));
    }
  };

  const deleteEvent = async (id) => {
    await api.delete(`/api/events/${id}`);
    setSelectedEvent(null);
    await loadEvents();
  };

  const downloadExport = async (format) => {
    const res = await api.get(`/api/events/export/${format}`, {
      params: { severity: severity !== 'ALL' ? severity : undefined, start_date: startDate || undefined },
      responseType: 'blob',
    });
    const url = window.URL.createObjectURL(new Blob([res.data]));
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', format === 'pdf' ? 'sentinel_ai_report.pdf' : 'sentinel_ai_incidents.csv');
    document.body.appendChild(link);
    link.click();
    link.remove();
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-center">
        <div>
          <h1 className="text-xl font-bold tracking-wide text-white">Security Event & Incident Management</h1>
          <p className="text-xs font-mono text-slate-400">
            Search, triage, review, resolve, and export persisted security incidents
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={() => downloadExport('csv')}
            className="flex items-center gap-1.5 rounded-lg border border-slate-700 bg-[#0d1420] px-3 py-2 text-xs font-mono text-slate-200 hover:border-cyan-500/40"
          >
            <FileSpreadsheet className="h-3.5 w-3.5 text-emerald-400" />
            Export CSV
          </button>
          <button
            onClick={() => downloadExport('pdf')}
            className="flex items-center gap-1.5 rounded-lg border border-cyan-500/30 bg-cyan-500/10 px-3 py-2 text-xs font-mono text-cyan-300 hover:bg-cyan-500/20"
          >
            <FileText className="h-3.5 w-3.5" />
            Export PDF
          </button>
        </div>
      </div>

      {/* Filters */}
      <div className="tactical-panel grid grid-cols-1 gap-3 rounded-xl p-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="relative">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search event type, label, UID..."
            className="w-full rounded-lg border border-slate-700 bg-[#0d1420] py-2 pl-9 pr-3 text-xs text-white outline-none focus:border-cyan-400"
          />
        </div>
        <select
          value={severity}
          onChange={(e) => setSeverity(e.target.value)}
          className="rounded-lg border border-slate-700 bg-[#0d1420] px-3 py-2 text-xs font-mono text-white"
        >
          <option value="ALL">All Severities</option>
          <option value="CRITICAL">CRITICAL</option>
          <option value="HIGH">HIGH</option>
          <option value="MEDIUM">MEDIUM</option>
          <option value="LOW">LOW</option>
        </select>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="rounded-lg border border-slate-700 bg-[#0d1420] px-3 py-2 text-xs font-mono text-white"
        >
          <option value="ALL">All Statuses</option>
          <option value="OPEN">OPEN</option>
          <option value="REVIEWED">REVIEWED</option>
          <option value="RESOLVED">RESOLVED</option>
        </select>
        <input
          type="date"
          value={startDate}
          onChange={(e) => setStartDate(e.target.value)}
          className="rounded-lg border border-slate-700 bg-[#0d1420] px-3 py-2 text-xs font-mono text-slate-200"
        />
      </div>

      {/* Events Table */}
      <div className="tactical-panel overflow-hidden rounded-xl">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-800 bg-[#0a0f17] font-mono uppercase text-slate-400">
                <th className="px-4 py-3">Event ID</th>
                <th className="px-4 py-3">Type / Label</th>
                <th className="px-4 py-3">Severity</th>
                <th className="px-4 py-3">Confidence</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Timestamp</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {events.length === 0 ? (
                <tr>
                  <td colSpan={7} className="py-12 text-center font-mono text-slate-500">
                    <ShieldAlert className="mx-auto mb-2 h-8 w-8 opacity-30" />
                    No security incidents match your current filter.
                  </td>
                </tr>
              ) : (
                events.map((ev) => (
                  <tr key={ev.id} className="hover:bg-slate-800/30">
                    <td className="px-4 py-3 font-mono text-cyan-300">{ev.event_uid}</td>
                    <td className="px-4 py-3">
                      <div className="font-semibold text-slate-100">{ev.label}</div>
                      <div className="text-[11px] text-slate-400">{ev.event_type}</div>
                    </td>
                    <td className="px-4 py-3">
                      <span
                        className={`rounded px-2 py-0.5 font-mono text-[10px] font-semibold ${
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
                    <td className="px-4 py-3 font-mono text-slate-300">{(ev.confidence * 100).toFixed(1)}%</td>
                    <td className="px-4 py-3">
                      <span
                        className={`rounded px-2 py-0.5 font-mono text-[10px] ${
                          ev.status === 'RESOLVED'
                            ? 'bg-emerald-500/15 text-emerald-300'
                            : ev.status === 'REVIEWED'
                              ? 'bg-sky-500/15 text-sky-300'
                              : 'bg-slate-700 text-slate-200'
                        }`}
                      >
                        {ev.status}
                      </span>
                    </td>
                    <td className="px-4 py-3 font-mono text-slate-400">
                      {new Date(ev.created_at).toLocaleString()}
                    </td>
                    <td className="px-4 py-3 text-right">
                      <div className="flex items-center justify-end gap-1.5">
                        <button
                          onClick={() => setSelectedEvent(ev)}
                          className="rounded p-1.5 text-slate-400 hover:bg-slate-800 hover:text-cyan-300"
                          title="Inspect Details & Evidence"
                        >
                          <Eye className="h-4 w-4" />
                        </button>
                        {ev.status !== 'RESOLVED' && (
                          <button
                            onClick={() => updateStatus(ev.id, 'RESOLVED')}
                            className="rounded p-1.5 text-slate-400 hover:bg-slate-800 hover:text-emerald-400"
                            title="Mark Resolved"
                          >
                            <CheckCircle2 className="h-4 w-4" />
                          </button>
                        )}
                        <button
                          onClick={() => deleteEvent(ev.id)}
                          className="rounded p-1.5 text-slate-400 hover:bg-slate-800 hover:text-red-400"
                          title="Delete Event"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Event Detail Modal */}
      {selectedEvent && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm">
          <div className="tactical-panel w-full max-w-2xl rounded-xl p-6">
            <div className="mb-4 flex items-center justify-between">
              <div>
                <span className="font-mono text-xs text-cyan-400">{selectedEvent.event_uid}</span>
                <h3 className="text-lg font-bold text-white">{selectedEvent.label}</h3>
              </div>
              <button onClick={() => setSelectedEvent(null)} className="text-slate-400 hover:text-white">
                <X className="h-5 w-5" />
              </button>
            </div>

            {selectedEvent.evidence_url && (
              <div className="mb-4 overflow-hidden rounded-lg border border-slate-800 bg-black">
                <img src={selectedEvent.evidence_url} alt="Event Evidence" className="max-h-80 w-full object-contain" />
              </div>
            )}

            <p className="text-sm text-slate-300">{selectedEvent.description}</p>

            <div className="mt-4 grid grid-cols-2 gap-3 rounded-lg border border-slate-800 bg-[#0b111b] p-3 text-xs font-mono sm:grid-cols-4">
              <div>
                <div className="text-slate-500">SEVERITY</div>
                <div className="text-white">{selectedEvent.severity}</div>
              </div>
              <div>
                <div className="text-slate-500">CONFIDENCE</div>
                <div className="text-white">{(selectedEvent.confidence * 100).toFixed(1)}%</div>
              </div>
              <div>
                <div className="text-slate-500">CAMERA</div>
                <div className="text-white">{selectedEvent.camera_id ? `CAM-${selectedEvent.camera_id}` : 'Uploaded'}</div>
              </div>
              <div>
                <div className="text-slate-500">STATUS</div>
                <div className="text-cyan-300">{selectedEvent.status}</div>
              </div>
            </div>

            <div className="mt-5 flex flex-wrap justify-end gap-2">
              {selectedEvent.evidence_url && (
                <a
                  href={selectedEvent.evidence_url}
                  download
                  className="flex items-center gap-1.5 rounded-lg border border-slate-700 px-3 py-2 text-xs font-mono text-slate-200 hover:border-cyan-500/40"
                >
                  <Download className="h-3.5 w-3.5" />
                  Download Evidence
                </a>
              )}
              <button
                onClick={() => updateStatus(selectedEvent.id, 'REVIEWED')}
                className="rounded-lg border border-sky-500/40 bg-sky-500/15 px-3 py-2 text-xs font-mono text-sky-300"
              >
                Mark Reviewed
              </button>
              <button
                onClick={() => updateStatus(selectedEvent.id, 'RESOLVED')}
                className="rounded-lg bg-emerald-500 px-4 py-2 text-xs font-bold text-slate-950 hover:bg-emerald-400"
              >
                Mark Resolved
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
