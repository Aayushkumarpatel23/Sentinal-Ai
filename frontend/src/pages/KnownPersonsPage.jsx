import React, { useEffect, useState } from 'react';
import {
  Camera,
  Edit3,
  History,
  Plus,
  Search,
  ShieldAlert,
  Trash2,
  Upload,
  UserCheck,
  X,
} from 'lucide-react';
import api from '../services/api';

const CATEGORIES = ['Authorized', 'Family', 'Staff', 'Security', 'VIP', 'Watchlist'];

export default function KnownPersonsPage() {
  const [persons, setPersons] = useState([]);
  const [cameras, setCameras] = useState([]);
  const [search, setSearch] = useState('');
  const [modalOpen, setModalOpen] = useState(false);
  const [enrollMode, setEnrollMode] = useState('upload'); // 'upload' | 'webcam'

  const [form, setForm] = useState({
    name: '',
    category: 'Authorized',
    description: '',
    alert_on_sight: false,
    restricted_zone_exempt: true,
    camera_id: '',
  });
  const [files, setFiles] = useState([]);
  const [editingPerson, setEditingPerson] = useState(null);
  const [historyModal, setHistoryModal] = useState({ open: false, person: null, items: [] });
  const [statusMsg, setStatusMsg] = useState('');
  const [errorMsg, setErrorMsg] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const loadData = async () => {
    try {
      const [pRes, cRes] = await Promise.all([
        api.get('/api/persons', { params: search ? { search } : {} }),
        api.get('/api/cameras'),
      ]);
      setPersons(pRes.data || []);
      const cams = cRes.data || [];
      setCameras(cams);
      if (!form.camera_id && cams.length > 0) {
        setForm((prev) => ({ ...prev, camera_id: String(cams[0].id) }));
      }
    } catch (err) {
      console.error(err);
    }
  };

  useEffect(() => {
    loadData();
  }, [search]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setErrorMsg('');
    setSubmitting(true);
    try {
      if (editingPerson) {
        await api.put(`/api/persons/${editingPerson.id}`, {
          name: form.name,
          category: form.category,
          description: form.description,
          alert_on_sight: form.alert_on_sight,
          restricted_zone_exempt: form.restricted_zone_exempt,
        });
        if (files.length > 0) {
          const fd = new FormData();
          for (const f of files) fd.append('files', f);
          await api.post(`/api/persons/${editingPerson.id}/photos`, fd);
        }
        setStatusMsg(`Updated profile for ${form.name}.`);
      } else if (enrollMode === 'upload') {
        const fd = new FormData();
        fd.append('name', form.name);
        fd.append('category', form.category);
        fd.append('description', form.description);
        fd.append('alert_on_sight', String(form.alert_on_sight));
        fd.append('restricted_zone_exempt', String(form.restricted_zone_exempt));
        for (const f of files) fd.append('files', f);
        await api.post('/api/persons', fd);
        setStatusMsg(`Enrolled ${form.name} into InsightFace biometric gallery.`);
      } else {
        const fd = new FormData();
        fd.append('camera_id', form.camera_id);
        fd.append('name', form.name);
        fd.append('category', form.category);
        fd.append('description', form.description);
        fd.append('alert_on_sight', String(form.alert_on_sight));
        fd.append('restricted_zone_exempt', String(form.restricted_zone_exempt));
        await api.post('/api/persons/capture-from-camera', fd);
        setStatusMsg(`Captured & enrolled ${form.name} from live webcam.`);
      }
      setModalOpen(false);
      setEditingPerson(null);
      setFiles([]);
      await loadData();
    } catch (err) {
      setErrorMsg(err?.response?.data?.detail || 'Failed to save person profile.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (id) => {
    await api.delete(`/api/persons/${id}`);
    await loadData();
  };

  const openHistory = async (person) => {
    const res = await api.get(`/api/persons/${person.id}/history`);
    setHistoryModal({ open: true, person, items: res.data || [] });
  };

  const openCreate = () => {
    setEditingPerson(null);
    setForm({
      name: '',
      category: 'Authorized',
      description: '',
      alert_on_sight: false,
      restricted_zone_exempt: true,
      camera_id: cameras[0]?.id ? String(cameras[0].id) : '',
    });
    setFiles([]);
    setErrorMsg('');
    setModalOpen(true);
  };

  const openEdit = (p) => {
    setEditingPerson(p);
    setEnrollMode('upload');
    setForm({
      name: p.name,
      category: p.category,
      description: p.description || '',
      alert_on_sight: p.alert_on_sight,
      restricted_zone_exempt: p.restricted_zone_exempt,
      camera_id: cameras[0]?.id ? String(cameras[0].id) : '',
    });
    setFiles([]);
    setErrorMsg('');
    setModalOpen(true);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-xl font-bold tracking-wide text-white">Known Persons & Biometric Registry</h1>
          <p className="text-xs font-mono text-slate-400">
            InsightFace 512-D embeddings with configurable alert exceptions and zone exemptions
          </p>
        </div>

        <div className="flex items-center gap-3">
          <div className="relative">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search registered people..."
              className="rounded-lg border border-slate-700 bg-[#0d1420] py-2 pl-9 pr-3 text-xs text-white outline-none focus:border-cyan-400"
            />
          </div>
          <button
            onClick={openCreate}
            className="flex items-center gap-1.5 rounded-lg bg-cyan-500 px-4 py-2 text-xs font-bold text-slate-950 hover:bg-cyan-400"
          >
            <Plus className="h-4 w-4" />
            Register Person
          </button>
        </div>
      </div>

      {statusMsg && (
        <div className="rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-4 py-2 text-xs font-mono text-emerald-300">
          {statusMsg}
        </div>
      )}

      {persons.length === 0 ? (
        <div className="tactical-panel flex h-64 flex-col items-center justify-center rounded-xl text-center text-slate-500">
          <UserCheck className="mb-3 h-10 w-10 opacity-30" />
          <p className="text-sm font-medium text-slate-300">No known persons registered yet.</p>
          <p className="mt-1 text-xs">Upload photos or capture directly from your webcam to enable face identification.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
          {persons.map((p) => (
            <div key={p.id} className="tactical-panel flex flex-col justify-between rounded-xl p-4">
              <div>
                <div className="flex items-start justify-between gap-3">
                  <div className="flex items-center gap-3">
                    {p.photos[0] ? (
                      <img
                        src={p.photos[0].image_path}
                        alt={p.name}
                        className="h-14 w-14 rounded-lg border border-cyan-500/30 object-cover"
                      />
                    ) : (
                      <div className="flex h-14 w-14 items-center justify-center rounded-lg border border-slate-700 bg-slate-900">
                        <UserCheck className="h-6 w-6 text-slate-500" />
                      </div>
                    )}
                    <div>
                      <h3 className="text-base font-bold text-white">{p.name}</h3>
                      <span className="inline-block rounded border border-cyan-500/30 bg-cyan-500/10 px-2 py-0.5 text-[10px] font-mono text-cyan-300">
                        {p.category}
                      </span>
                    </div>
                  </div>

                  <div className="flex items-center gap-1.5">
                    <button onClick={() => openHistory(p)} className="rounded p-1.5 text-slate-400 hover:bg-slate-800 hover:text-cyan-300" title="Recognition History">
                      <History className="h-4 w-4" />
                    </button>
                    <button onClick={() => openEdit(p)} className="rounded p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white" title="Edit">
                      <Edit3 className="h-4 w-4" />
                    </button>
                    <button onClick={() => handleDelete(p.id)} className="rounded p-1.5 text-slate-400 hover:bg-slate-800 hover:text-red-400" title="Delete">
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>

                {p.description && <p className="mt-3 text-xs text-slate-400">{p.description}</p>}

                {/* Additional stored face thumbnails */}
                {p.photos.length > 1 && (
                  <div className="mt-3 flex flex-wrap gap-1.5">
                    {p.photos.map((ph) => (
                      <img
                        key={ph.id}
                        src={ph.image_path}
                        alt="Face sample"
                        className="h-9 w-9 rounded border border-slate-700 object-cover"
                      />
                    ))}
                  </div>
                )}
              </div>

              <div className="mt-4 space-y-1.5 border-t border-slate-800 pt-3 text-[11px] font-mono">
                <div className="flex justify-between text-slate-400">
                  <span>Embeddings: {p.photos.length}</span>
                  <span>Detections: {p.detection_count}</span>
                </div>
                <div className="flex justify-between text-slate-400">
                  <span>Last Seen:</span>
                  <span className="text-slate-200">
                    {p.last_detected_at ? new Date(p.last_detected_at).toLocaleString() : 'Never'}
                  </span>
                </div>
                <div className="flex flex-wrap gap-1.5 pt-1">
                  {p.alert_on_sight && (
                    <span className="flex items-center gap-1 rounded bg-red-500/20 px-2 py-0.5 text-[10px] text-red-300">
                      <ShieldAlert className="h-3 w-3" /> Alert-on-Sight Active
                    </span>
                  )}
                  {!p.restricted_zone_exempt && (
                    <span className="rounded bg-amber-500/15 px-2 py-0.5 text-[10px] text-amber-300">
                      Zone Restricted
                    </span>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Register / Edit Modal */}
      {modalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm">
          <div className="tactical-panel w-full max-w-lg rounded-xl p-6">
            <div className="mb-4 flex items-center justify-between">
              <h3 className="text-base font-bold text-white">
                {editingPerson ? `Edit ${editingPerson.name}` : 'Register Known Person'}
              </h3>
              <button onClick={() => setModalOpen(false)} className="text-slate-400 hover:text-white">
                <X className="h-4 w-4" />
              </button>
            </div>

            {!editingPerson && (
              <div className="mb-4 flex gap-2">
                <button
                  type="button"
                  onClick={() => setEnrollMode('upload')}
                  className={`flex flex-1 items-center justify-center gap-2 rounded-lg border py-2 text-xs font-mono ${
                    enrollMode === 'upload'
                      ? 'border-cyan-500/40 bg-cyan-500/15 text-cyan-300'
                      : 'border-slate-800 text-slate-400'
                  }`}
                >
                  <Upload className="h-3.5 w-3.5" />
                  Upload Photos
                </button>
                <button
                  type="button"
                  onClick={() => setEnrollMode('webcam')}
                  className={`flex flex-1 items-center justify-center gap-2 rounded-lg border py-2 text-xs font-mono ${
                    enrollMode === 'webcam'
                      ? 'border-cyan-500/40 bg-cyan-500/15 text-cyan-300'
                      : 'border-slate-800 text-slate-400'
                  }`}
                >
                  <Camera className="h-3.5 w-3.5" />
                  Capture from Webcam
                </button>
              </div>
            )}

            {errorMsg && (
              <div className="mb-3 rounded border border-red-500/40 bg-red-500/10 p-2.5 text-xs text-red-300">
                {errorMsg}
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-3 text-xs">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="mb-1 block font-mono text-slate-400">Full Name</label>
                  <input
                    required
                    value={form.name}
                    onChange={(e) => setForm({ ...form, name: e.target.value })}
                    className="w-full rounded-lg border border-slate-700 bg-[#0d1420] px-3 py-2 text-white"
                  />
                </div>
                <div>
                  <label className="mb-1 block font-mono text-slate-400">Category</label>
                  <select
                    value={form.category}
                    onChange={(e) => setForm({ ...form, category: e.target.value })}
                    className="w-full rounded-lg border border-slate-700 bg-[#0d1420] px-3 py-2 text-white"
                  >
                    {CATEGORIES.map((c) => (
                      <option key={c} value={c}>
                        {c}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div>
                <label className="mb-1 block font-mono text-slate-400">Description / Role Notes</label>
                <textarea
                  rows={2}
                  value={form.description}
                  onChange={(e) => setForm({ ...form, description: e.target.value })}
                  className="w-full rounded-lg border border-slate-700 bg-[#0d1420] px-3 py-2 text-white"
                />
              </div>

              {(enrollMode === 'upload' || editingPerson) && (
                <div>
                  <label className="mb-1 block font-mono text-slate-400">
                    {editingPerson ? 'Add More Face Photos (Optional)' : 'Upload Face Photographs (1 or more)'}
                  </label>
                  <input
                    type="file"
                    accept="image/*"
                    multiple
                    required={!editingPerson && enrollMode === 'upload'}
                    onChange={(e) => setFiles(Array.from(e.target.files || []))}
                    className="w-full rounded-lg border border-slate-700 bg-[#0d1420] p-2 text-slate-300"
                  />
                </div>
              )}

              {!editingPerson && enrollMode === 'webcam' && (
                <div>
                  <label className="mb-1 block font-mono text-slate-400">Select Active Camera</label>
                  <select
                    value={form.camera_id}
                    onChange={(e) => setForm({ ...form, camera_id: e.target.value })}
                    className="w-full rounded-lg border border-slate-700 bg-[#0d1420] px-3 py-2 text-white"
                  >
                    {cameras.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.name} ({c.status})
                      </option>
                    ))}
                  </select>
                  <p className="mt-1 text-[11px] text-amber-300">
                    Ensure the camera is started in Live Surveillance and the person is facing the lens.
                  </p>
                </div>
              )}

              <div className="space-y-2 rounded-lg border border-slate-800 bg-[#0b111b] p-3">
                <label className="flex cursor-pointer items-center gap-2 text-slate-200">
                  <input
                    type="checkbox"
                    checked={form.restricted_zone_exempt}
                    onChange={(e) => setForm({ ...form, restricted_zone_exempt: e.target.checked })}
                    className="accent-cyan-400"
                  />
                  <span>Exempt from Restricted Zone intrusion alerts</span>
                </label>
                <label className="flex cursor-pointer items-center gap-2 text-slate-200">
                  <input
                    type="checkbox"
                    checked={form.alert_on_sight}
                    onChange={(e) => setForm({ ...form, alert_on_sight: e.target.checked })}
                    className="accent-red-500"
                  />
                  <span className="text-red-300">Exception: Always trigger alert when this person is detected</span>
                </label>
              </div>

              <button
                type="submit"
                disabled={submitting}
                className="w-full rounded-lg bg-cyan-500 py-2.5 font-bold text-slate-950 hover:bg-cyan-400 disabled:opacity-50"
              >
                {submitting ? 'Extracting Facial Embeddings...' : editingPerson ? 'Save Changes' : 'Enroll Biometric Profile'}
              </button>
            </form>
          </div>
        </div>
      )}

      {/* Recognition History Modal */}
      {historyModal.open && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm">
          <div className="tactical-panel w-full max-w-lg rounded-xl p-6">
            <div className="mb-4 flex items-center justify-between">
              <h3 className="text-base font-bold text-white">Recognition History — {historyModal.person?.name}</h3>
              <button onClick={() => setHistoryModal({ open: false, person: null, items: [] })} className="text-slate-400 hover:text-white">
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="max-h-72 space-y-2 overflow-y-auto text-xs font-mono">
              {historyModal.items.length === 0 ? (
                <p className="py-6 text-center text-slate-500">No recognition events recorded yet.</p>
              ) : (
                historyModal.items.map((item) => (
                  <div key={item.id} className="rounded-lg border border-slate-800 bg-[#0b111b] p-3">
                    <div className="flex justify-between text-cyan-300">
                      <span>{item.event_type}</span>
                      <span>{(item.confidence * 100).toFixed(1)}%</span>
                    </div>
                    <p className="mt-1 text-slate-300">{item.description}</p>
                    <p className="mt-1 text-[10px] text-slate-500">{new Date(item.created_at).toLocaleString()}</p>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
