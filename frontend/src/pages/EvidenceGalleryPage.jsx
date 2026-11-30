import React, { useEffect, useState } from 'react';
import { Download, Image as ImageIcon, Search, Trash2, X } from 'lucide-react';
import api from '../services/api';

export default function EvidenceGalleryPage() {
  const [items, setItems] = useState([]);
  const [captureType, setCaptureType] = useState('ALL');
  const [search, setSearch] = useState('');
  const [preview, setPreview] = useState(null);

  const loadEvidence = async () => {
    try {
      const params = {};
      if (captureType !== 'ALL') params.capture_type = captureType;
      if (search) params.search = search;
      const res = await api.get('/api/evidence', { params });
      setItems(res.data || []);
    } catch (err) {
      console.error(err);
    }
  };

  useEffect(() => {
    loadEvidence();
  }, [captureType, search]);

  const handleDownload = async (item) => {
    const res = await api.get(`/api/evidence/${item.id}/download`, { responseType: 'blob' });
    const url = window.URL.createObjectURL(new Blob([res.data]));
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', item.file_name);
    document.body.appendChild(link);
    link.click();
    link.remove();
  };

  const handleDelete = async (id) => {
    await api.delete(`/api/evidence/${id}`);
    setPreview(null);
    await loadEvidence();
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-xl font-bold tracking-wide text-white">Forensic Evidence Gallery</h1>
          <p className="text-xs font-mono text-slate-400">
            Timestamped incident snapshots and manual optical captures stored securely
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="relative">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search evidence..."
              className="rounded-lg border border-slate-700 bg-[#0d1420] py-2 pl-9 pr-3 text-xs text-white outline-none focus:border-cyan-400"
            />
          </div>
          <select
            value={captureType}
            onChange={(e) => setCaptureType(e.target.value)}
            className="rounded-lg border border-slate-700 bg-[#0d1420] px-3 py-2 text-xs font-mono text-white"
          >
            <option value="ALL">All Captures</option>
            <option value="weapon">Weapon Detections</option>
            <option value="intrusion">Intrusions</option>
            <option value="activity">Suspicious Activity</option>
            <option value="manual_snapshot">Manual Screenshots</option>
          </select>
        </div>
      </div>

      {items.length === 0 ? (
        <div className="tactical-panel flex h-64 flex-col items-center justify-center rounded-xl text-center text-slate-500">
          <ImageIcon className="mb-3 h-10 w-10 opacity-30" />
          <p className="text-sm text-slate-300">No evidence snapshots captured yet.</p>
          <p className="mt-1 text-xs">Snapshots appear automatically on security triggers or via manual Screenshot.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          {items.map((item) => (
            <div key={item.id} className="tactical-panel overflow-hidden rounded-xl transition hover:border-cyan-500/40">
              <div className="relative aspect-video cursor-pointer bg-black" onClick={() => setPreview(item)}>
                <img src={item.file_path} alt={item.label} className="h-full w-full object-cover" />
                <span className="absolute left-2 top-2 rounded bg-black/75 px-2 py-0.5 text-[10px] font-mono uppercase text-cyan-300">
                  {item.capture_type}
                </span>
              </div>
              <div className="p-3.5">
                <div className="truncate text-sm font-semibold text-white">{item.label || item.file_name}</div>
                <div className="mt-1 flex items-center justify-between text-[11px] font-mono text-slate-400">
                  <span>{new Date(item.created_at).toLocaleString()}</span>
                  <span>{(item.confidence * 100).toFixed(0)}%</span>
                </div>
                <div className="mt-3 flex items-center justify-end gap-2 border-t border-slate-800 pt-2.5">
                  <button
                    onClick={() => handleDownload(item)}
                    className="flex items-center gap-1 rounded px-2 py-1 text-xs font-mono text-cyan-300 hover:bg-cyan-500/10"
                  >
                    <Download className="h-3.5 w-3.5" />
                    Download
                  </button>
                  <button
                    onClick={() => handleDelete(item.id)}
                    className="flex items-center gap-1 rounded px-2 py-1 text-xs font-mono text-red-400 hover:bg-red-500/10"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                    Delete
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {preview && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-4 backdrop-blur-sm">
          <div className="tactical-panel w-full max-w-3xl rounded-xl p-5">
            <div className="mb-3 flex items-center justify-between">
              <div>
                <h3 className="text-base font-bold text-white">{preview.label}</h3>
                <p className="text-xs font-mono text-slate-400">{preview.file_name}</p>
              </div>
              <button onClick={() => setPreview(null)} className="text-slate-400 hover:text-white">
                <X className="h-5 w-5" />
              </button>
            </div>
            <img src={preview.file_path} alt={preview.label} className="max-h-[70vh] w-full rounded-lg bg-black object-contain" />
          </div>
        </div>
      )}
    </div>
  );
}
