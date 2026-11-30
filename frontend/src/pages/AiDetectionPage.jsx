import React, { useEffect, useState } from 'react';
import { Cpu, Save, ShieldAlert, Upload } from 'lucide-react';
import api from '../services/api';

export default function AiDetectionPage() {
  const [health, setHealth] = useState(null);
  const [settings, setSettings] = useState(null);
  const [saving, setSaving] = useState(false);
  const [savedMsg, setSavedMsg] = useState('');

  // Image Diagnostics State
  const [testFile, setTestFile] = useState(null);
  const [testResult, setTestResult] = useState(null);
  const [testing, setTesting] = useState(false);

  useEffect(() => {
    Promise.all([api.get('/api/system/health'), api.get('/api/settings/detection')])
      .then(([hRes, sRes]) => {
        setHealth(hRes.data);
        setSettings(sRes.data);
      })
      .catch(console.error);
  }, []);

  const handleSaveSettings = async (e) => {
    e.preventDefault();
    setSaving(true);
    setSavedMsg('');
    try {
      const res = await api.put('/api/settings/detection', settings);
      setSettings(res.data);
      setSavedMsg('AI detection thresholds and pipeline rules saved.');
      setTimeout(() => setSavedMsg(''), 4000);
    } finally {
      setSaving(false);
    }
  };

  const handleRunTestImage = async (e) => {
    e.preventDefault();
    if (!testFile) return;
    setTesting(true);
    try {
      const fd = new FormData();
      fd.append('file', testFile);
      const res = await api.post('/api/events/ai/analyze-image', fd);
      setTestResult(res.data);
    } finally {
      setTesting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold tracking-wide text-white">AI Detection Models & Rule Engine</h1>
        <p className="text-xs font-mono text-slate-400">
          Inspect loaded PyTorch/ONNX inference models, tune thresholds, and run live image diagnostics
        </p>
      </div>

      {/* Model Cards */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">
        {health?.ai_engine?.models &&
          Object.entries(health.ai_engine.models).map(([key, info]) => (
            <div key={key} className="tactical-panel rounded-xl p-4">
              <div className="flex items-center justify-between">
                <Cpu className="h-5 w-5 text-cyan-400" />
                <span
                  className={`rounded px-2 py-0.5 text-[10px] font-mono ${
                    info.loaded ? 'bg-emerald-500/20 text-emerald-300' : 'bg-amber-500/20 text-amber-300'
                  }`}
                >
                  {info.loaded ? 'LOADED' : 'LOADING'}
                </span>
              </div>
              <h3 className="mt-3 text-sm font-bold uppercase text-white">{key.replace('_', ' ')}</h3>
              <p className="mt-1 text-xs font-mono text-cyan-300">{info.model}</p>
              <p className="mt-1 text-[11px] font-mono text-slate-400">Device: {info.device?.toUpperCase()}</p>
              {info.classes && (
                <p className="mt-2 text-[11px] text-slate-400 truncate" title={info.classes.join(', ')}>
                  Classes: {info.classes.join(', ')}
                </p>
              )}
            </div>
          ))}
      </div>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        {/* Rule & Threshold Configuration */}
        <form onSubmit={handleSaveSettings} className="tactical-panel space-y-4 rounded-xl p-5 xl:col-span-7">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-bold uppercase tracking-wider text-white">Detection Thresholds & Activity Rules</h2>
            <button
              type="submit"
              disabled={saving || !settings}
              className="flex items-center gap-1.5 rounded-lg bg-cyan-500 px-3.5 py-1.5 text-xs font-bold text-slate-950 hover:bg-cyan-400"
            >
              <Save className="h-3.5 w-3.5" />
              {saving ? 'Saving...' : 'Save Rules'}
            </button>
          </div>

          {savedMsg && (
            <div className="rounded border border-emerald-500/40 bg-emerald-500/10 px-3 py-2 text-xs text-emerald-300">
              {savedMsg}
            </div>
          )}

          {settings && (
            <div className="grid grid-cols-1 gap-4 text-xs sm:grid-cols-2">
              <div>
                <label className="mb-1 flex justify-between font-mono text-slate-300">
                  <span>Object Confidence</span>
                  <span className="text-cyan-300">{(settings.object_confidence * 100).toFixed(0)}%</span>
                </label>
                <input
                  type="range"
                  min="0.2"
                  max="0.9"
                  step="0.05"
                  value={settings.object_confidence}
                  onChange={(e) => setSettings({ ...settings, object_confidence: Number(e.target.value) })}
                  className="w-full accent-cyan-400"
                />
              </div>

              <div>
                <label className="mb-1 flex justify-between font-mono text-slate-300">
                  <span>Weapon Confidence</span>
                  <span className="text-red-300">{(settings.weapon_confidence * 100).toFixed(0)}%</span>
                </label>
                <input
                  type="range"
                  min="0.25"
                  max="0.95"
                  step="0.05"
                  value={settings.weapon_confidence}
                  onChange={(e) => setSettings({ ...settings, weapon_confidence: Number(e.target.value) })}
                  className="w-full accent-red-500"
                />
              </div>

              <div>
                <label className="mb-1 flex justify-between font-mono text-slate-300">
                  <span>Face Match Threshold</span>
                  <span className="text-emerald-300">{(settings.face_similarity_threshold * 100).toFixed(0)}%</span>
                </label>
                <input
                  type="range"
                  min="0.25"
                  max="0.85"
                  step="0.02"
                  value={settings.face_similarity_threshold}
                  onChange={(e) => setSettings({ ...settings, face_similarity_threshold: Number(e.target.value) })}
                  className="w-full accent-emerald-400"
                />
              </div>

              <div>
                <label className="mb-1 flex justify-between font-mono text-slate-300">
                  <span>Loitering Timeout (sec)</span>
                  <span className="text-cyan-300">{settings.loitering_seconds}s</span>
                </label>
                <input
                  type="number"
                  min="2"
                  max="120"
                  value={settings.loitering_seconds}
                  onChange={(e) => setSettings({ ...settings, loitering_seconds: Number(e.target.value) })}
                  className="w-full rounded border border-slate-700 bg-[#0d1420] px-2.5 py-1.5 font-mono text-white"
                />
              </div>

              <div>
                <label className="mb-1 block font-mono text-slate-300">Fall Torso Angle (deg)</label>
                <input
                  type="number"
                  min="30"
                  max="85"
                  value={settings.fall_angle_threshold}
                  onChange={(e) => setSettings({ ...settings, fall_angle_threshold: Number(e.target.value) })}
                  className="w-full rounded border border-slate-700 bg-[#0d1420] px-2.5 py-1.5 font-mono text-white"
                />
              </div>

              <div>
                <label className="mb-1 block font-mono text-slate-300">Crowd Alert Count</label>
                <input
                  type="number"
                  min="2"
                  max="30"
                  value={settings.crowd_count_threshold}
                  onChange={(e) => setSettings({ ...settings, crowd_count_threshold: Number(e.target.value) })}
                  className="w-full rounded border border-slate-700 bg-[#0d1420] px-2.5 py-1.5 font-mono text-white"
                />
              </div>

              <div>
                <label className="mb-1 block font-mono text-slate-300">AI Frame Skip (Performance)</label>
                <input
                  type="number"
                  min="1"
                  max="8"
                  value={settings.frame_skip}
                  onChange={(e) => setSettings({ ...settings, frame_skip: Number(e.target.value) })}
                  className="w-full rounded border border-slate-700 bg-[#0d1420] px-2.5 py-1.5 font-mono text-white"
                />
              </div>

              <div>
                <label className="mb-1 block font-mono text-slate-300">Alert Cooldown (sec)</label>
                <input
                  type="number"
                  min="5"
                  max="300"
                  value={settings.alert_cooldown_seconds}
                  onChange={(e) => setSettings({ ...settings, alert_cooldown_seconds: Number(e.target.value) })}
                  className="w-full rounded border border-slate-700 bg-[#0d1420] px-2.5 py-1.5 font-mono text-white"
                />
              </div>

              <div className="sm:col-span-2 grid grid-cols-2 gap-2 rounded-lg border border-slate-800 bg-[#0b111b] p-3">
                {[
                  ['enable_object_detection', 'Object & ByteTrack'],
                  ['enable_face_recognition', 'Face Recognition'],
                  ['enable_weapon_detection', 'Weapon Detection'],
                  ['enable_activity_detection', 'Pose & Activity'],
                  ['enable_restricted_zones', 'Restricted Zones'],
                  ['monitoring_schedule_enabled', 'After-Hours Schedule'],
                ].map(([field, label]) => (
                  <label key={field} className="flex cursor-pointer items-center gap-2 text-slate-200">
                    <input
                      type="checkbox"
                      checked={Boolean(settings[field])}
                      onChange={(e) => setSettings({ ...settings, [field]: e.target.checked })}
                      className="accent-cyan-400"
                    />
                    <span>{label}</span>
                  </label>
                ))}
              </div>
            </div>
          )}
        </form>

        {/* On-Demand Image Inference Tester */}
        <div className="tactical-panel space-y-4 rounded-xl p-5 xl:col-span-5">
          <div className="flex items-center gap-2">
            <ShieldAlert className="h-4 w-4 text-cyan-400" />
            <h2 className="text-sm font-bold uppercase tracking-wider text-white">Model Inference Sandbox</h2>
          </div>
          <p className="text-xs text-slate-400">
            Upload any test photograph to verify live YOLOv8 object, dedicated weapon, and InsightFace recognition output.
          </p>

          <form onSubmit={handleRunTestImage} className="space-y-3">
            <input
              type="file"
              accept="image/*"
              required
              onChange={(e) => setTestFile(e.target.files?.[0] || null)}
              className="w-full rounded-lg border border-slate-700 bg-[#0d1420] p-2 text-xs text-slate-300"
            />
            <button
              type="submit"
              disabled={testing || !testFile}
              className="flex w-full items-center justify-center gap-2 rounded-lg bg-cyan-500 py-2 text-xs font-bold text-slate-950 hover:bg-cyan-400 disabled:opacity-50"
            >
              <Upload className="h-3.5 w-3.5" />
              {testing ? 'Running Neural Inference...' : 'Run AI Inference on Image'}
            </button>
          </form>

          {testResult && (
            <div className="space-y-2 rounded-lg border border-slate-800 bg-[#0b111b] p-3 text-xs font-mono">
              <div className="text-slate-400">
                Resolution: {testResult.width}x{testResult.height}
              </div>
              <div className="text-red-300">
                Weapons ({testResult.weapons.length}):{' '}
                {testResult.weapons.map((w) => `${w.label} (${(w.confidence * 100).toFixed(0)}%)`).join(', ') || 'None'}
              </div>
              <div className="text-emerald-300">
                Faces ({testResult.faces.length}):{' '}
                {testResult.faces.map((f) => `${f.name} [${f.status}]`).join(', ') || 'None'}
              </div>
              <div className="text-cyan-300">
                Objects ({testResult.objects.length}):{' '}
                {testResult.objects.map((o) => `${o.label} (${(o.confidence * 100).toFixed(0)}%)`).join(', ') || 'None'}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
