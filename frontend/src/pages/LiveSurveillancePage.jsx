import React, { useEffect, useRef, useState } from 'react';
import {
  Camera,
  Check,
  CircleDot,
  Crosshair,
  Maximize2,
  Minimize2,
  Pause,
  Play,
  Plus,
  Radio,
  Shield,
  Square,
  Trash2,
  Video,
  X,
} from 'lucide-react';
import ZoneCanvas from '../components/ZoneCanvas';
import { useSocket } from '../context/SocketContext';
import api from '../services/api';

const OPTICAL_FILTERS = [
  { id: 'normal', label: 'HD Optical', css: '' },
  { id: 'night', label: 'Night IR', css: 'brightness-110 contrast-125 sepia hue-rotate-[70deg] saturate-150' },
  { id: 'thermal', label: 'Thermal', css: 'contrast-150 saturate-200 hue-rotate-180 invert-[0.12]' },
  { id: 'mono', label: 'Tactical Mono', css: 'grayscale contrast-125' },
];

export default function LiveSurveillancePage() {
  const { framesByCamera } = useSocket();
  const containerRef = useRef(null);

  const [cameras, setCameras] = useState([]);
  const [selectedCamId, setSelectedCamId] = useState(null);
  const [opticalFilter, setOpticalFilter] = useState('normal');
  const [isFullscreen, setIsFullscreen] = useState(false);

  // Overlay visibility toggles
  const [showObjects, setShowObjects] = useState(true);
  const [showFaces, setShowFaces] = useState(true);
  const [showWeapons, setShowWeapons] = useState(true);
  const [showPoses, setShowPoses] = useState(true);

  // Restricted Zone Drawing
  const [isDrawingZone, setIsDrawingZone] = useState(false);
  const [draftPoints, setDraftPoints] = useState([]);
  const [newZoneName, setNewZoneName] = useState('Restricted Zone B');

  // Add Camera Modal
  const [showAddCam, setShowAddCam] = useState(false);
  const [newCam, setNewCam] = useState({ name: '', camera_type: 'usb', source: '1', location: 'Side Gate' });

  const [actionMessage, setActionMessage] = useState('');

  const loadCameras = async () => {
    try {
      const res = await api.get('/api/cameras');
      const list = res.data || [];
      setCameras(list);
      if (!selectedCamId && list.length > 0) {
        setSelectedCamId(list[0].id);
      }
    } catch (err) {
      console.error(err);
    }
  };

  useEffect(() => {
    loadCameras();
  }, []);

  const selectedCamera = cameras.find((c) => c.id === selectedCamId) || cameras[0];
  const livePayload = selectedCamera ? framesByCamera[selectedCamera.id] : null;
  const isRunning = livePayload ? livePayload.status !== 'OFFLINE' : selectedCamera?.is_active;
  const isPaused = livePayload ? livePayload.paused : selectedCamera?.is_paused;
  const isRecording = livePayload ? livePayload.is_recording : selectedCamera?.is_recording;

  const notify = (msg) => {
    setActionMessage(msg);
    setTimeout(() => setActionMessage(''), 4000);
  };

  const handleStart = async () => {
    if (!selectedCamera) return;
    await api.post(`/api/cameras/${selectedCamera.id}/start`);
    await loadCameras();
    notify(`Started optical feed on ${selectedCamera.name}`);
  };

  const handleStop = async () => {
    if (!selectedCamera) return;
    await api.post(`/api/cameras/${selectedCamera.id}/stop`);
    await loadCameras();
    notify(`Stopped feed on ${selectedCamera.name}`);
  };

  const handlePauseToggle = async () => {
    if (!selectedCamera) return;
    await api.post(`/api/cameras/${selectedCamera.id}/pause?paused=${!isPaused}`);
    await loadCameras();
  };

  const handleScreenshot = async () => {
    if (!selectedCamera) return;
    try {
      const res = await api.post(`/api/cameras/${selectedCamera.id}/screenshot`);
      notify(`Screenshot saved to Evidence Gallery (${res.data.file_name})`);
    } catch (err) {
      notify(err?.response?.data?.detail || 'Capture failed — ensure camera is active.');
    }
  };

  const handleRecordingToggle = async () => {
    if (!selectedCamera) return;
    try {
      if (isRecording) {
        const res = await api.post(`/api/cameras/${selectedCamera.id}/recording/stop`);
        notify(`Recording saved: ${res.data.recording_path}`);
      } else {
        await api.post(`/api/cameras/${selectedCamera.id}/recording/start`);
        notify('Video recording started.');
      }
      await loadCameras();
    } catch (err) {
      notify(err?.response?.data?.detail || 'Recording toggle failed.');
    }
  };

  const toggleFullscreen = () => {
    if (!document.fullscreenElement) {
      containerRef.current?.requestFullscreen?.();
      setIsFullscreen(true);
    } else {
      document.exitFullscreen?.();
      setIsFullscreen(false);
    }
  };

  const handleSaveZone = async () => {
    if (!selectedCamera || draftPoints.length < 3) return;
    await api.post('/api/cameras/zones', {
      camera_id: selectedCamera.id,
      name: newZoneName || 'Restricted Zone',
      polygon_points: draftPoints,
      is_active: true,
      trigger_for_unknown_only: true,
    });
    setIsDrawingZone(false);
    setDraftPoints([]);
    await loadCameras();
    notify('Restricted zone armed.');
  };

  const handleToggleZone = async (zone) => {
    await api.put(`/api/cameras/zones/${zone.id}`, { is_active: !zone.is_active });
    await loadCameras();
  };

  const handleDeleteZone = async (zoneId) => {
    await api.delete(`/api/cameras/zones/${zoneId}`);
    await loadCameras();
  };

  const handleAddCamera = async (e) => {
    e.preventDefault();
    const res = await api.post('/api/cameras', newCam);
    setShowAddCam(false);
    setNewCam({ name: '', camera_type: 'usb', source: '1', location: 'Side Gate' });
    await loadCameras();
    setSelectedCamId(res.data.id);
    notify(`Camera '${res.data.name}' added.`);
  };

  const activeFilterCss = OPTICAL_FILTERS.find((f) => f.id === opticalFilter)?.css || '';
  const dets = livePayload?.detections || { objects: [], faces: [], weapons: [], poses: [], triggered_zones: [] };

  return (
    <div className="space-y-5">
      {/* Top Toolbar */}
      <div className="flex flex-col justify-between gap-3 lg:flex-row lg:items-center">
        <div>
          <h1 className="text-xl font-bold tracking-wide text-white">Live Optical Surveillance</h1>
          <p className="text-xs font-mono text-slate-400">
            Real-time OpenCV webcam capture, ByteTrack, YOLOv8, InsightFace & Restricted Zone engine
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            value={selectedCamera?.id || ''}
            onChange={(e) => setSelectedCamId(Number(e.target.value))}
            className="rounded-lg border border-slate-700 bg-[#0d1420] px-3 py-2 text-xs font-mono text-white outline-none focus:border-cyan-400"
          >
            {cameras.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name} ({c.camera_type.toUpperCase()})
              </option>
            ))}
          </select>

          <button
            onClick={() => setShowAddCam(true)}
            className="flex items-center gap-1.5 rounded-lg border border-slate-700 bg-[#0d1420] px-3 py-2 text-xs font-mono text-slate-200 hover:border-cyan-500/40"
          >
            <Plus className="h-3.5 w-3.5 text-cyan-400" />
            Add Camera
          </button>

          {!isRunning ? (
            <button
              onClick={handleStart}
              className="flex items-center gap-1.5 rounded-lg bg-cyan-500 px-4 py-2 text-xs font-bold text-slate-950 hover:bg-cyan-400"
            >
              <Play className="h-3.5 w-3.5" />
              Start Camera
            </button>
          ) : (
            <button
              onClick={handleStop}
              className="flex items-center gap-1.5 rounded-lg bg-red-600 px-4 py-2 text-xs font-bold text-white hover:bg-red-500"
            >
              <Square className="h-3.5 w-3.5" />
              Stop Camera
            </button>
          )}
        </div>
      </div>

      {actionMessage && (
        <div className="rounded-lg border border-cyan-500/40 bg-cyan-500/10 px-4 py-2 text-xs font-mono text-cyan-200">
          {actionMessage}
        </div>
      )}

      {/* Main Surveillance Grid */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
        {/* Video Viewport + Controls */}
        <div className="space-y-3 xl:col-span-8">
          <div
            ref={containerRef}
            className="tactical-panel-cyan relative overflow-hidden rounded-xl bg-[#04060a]"
          >
            {/* Top HUD Bar */}
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800/80 bg-[#0a0f17]/90 px-4 py-2.5 text-[11px] font-mono">
              <div className="flex items-center gap-3">
                <span
                  className={`flex items-center gap-1.5 font-semibold ${
                    livePayload?.status === 'ONLINE'
                      ? 'text-emerald-400'
                      : livePayload?.status === 'PAUSED'
                        ? 'text-amber-400'
                        : livePayload?.status === 'ERROR'
                          ? 'text-red-400'
                          : 'text-slate-400'
                  }`}
                >
                  <Radio className="h-3.5 w-3.5" />
                  {livePayload?.status || selectedCamera?.status || 'OFFLINE'}
                </span>
                <span className="text-slate-600">|</span>
                <span className="text-cyan-300">FPS: {livePayload?.fps ?? 0}</span>
                <span className="text-slate-600">|</span>
                <span className="text-slate-300">AI LATENCY: {livePayload?.inference_ms ?? 0} ms</span>
                <span className="text-slate-600">|</span>
                <span className="text-emerald-300">
                  AI ENGINE: {isRunning && !isPaused ? 'ACTIVE' : isPaused ? 'PAUSED' : 'IDLE'}
                </span>
              </div>

              <div className="flex items-center gap-2">
                {isRecording && (
                  <span className="flex items-center gap-1 rounded bg-red-500/20 px-2 py-0.5 text-red-400 animate-pulse">
                    <CircleDot className="h-3 w-3" /> REC
                  </span>
                )}
                <button
                  onClick={toggleFullscreen}
                  className="rounded border border-slate-700 p-1 text-slate-300 hover:border-cyan-500/40 hover:text-cyan-300"
                  title="Fullscreen"
                >
                  {isFullscreen ? <Minimize2 className="h-3.5 w-3.5" /> : <Maximize2 className="h-3.5 w-3.5" />}
                </button>
              </div>
            </div>

            {/* Video Feed Stage */}
            <div className="relative aspect-video w-full overflow-hidden bg-black">
              {livePayload?.frame_b64 ? (
                <img
                  src={`data:image/jpeg;base64,${livePayload.frame_b64}`}
                  alt="Live Surveillance Stream"
                  className={`h-full w-full object-contain ${activeFilterCss}`}
                />
              ) : (
                <div className="flex h-full w-full flex-col items-center justify-center text-center text-slate-500">
                  <Camera className="mb-3 h-12 w-12 opacity-30" />
                  <p className="text-sm font-mono text-slate-300">
                    {livePayload?.error || 'Optical sensor standby. Click "Start Camera" to activate live laptop webcam.'}
                  </p>
                  {!isRunning && (
                    <button
                      onClick={handleStart}
                      className="mt-4 flex items-center gap-2 rounded-lg border border-cyan-500/40 bg-cyan-500/15 px-4 py-2 text-xs font-mono text-cyan-300 hover:bg-cyan-500/25"
                    >
                      <Play className="h-3.5 w-3.5" />
                      Initialize Webcam Feed
                    </button>
                  )}
                </div>
              )}

              {/* Vector HUD + Polygon Drawing Overlay */}
              <ZoneCanvas
                detections={dets}
                zones={selectedCamera?.zones || []}
                triggeredZones={dets.triggered_zones || []}
                isDrawingZone={isDrawingZone}
                draftPoints={draftPoints}
                onAddPoint={(pt) => setDraftPoints((prev) => [...prev, pt])}
                showObjects={showObjects}
                showFaces={showFaces}
                showWeapons={showWeapons}
                showPoses={showPoses}
              />

              {/* Subtle Tactical Reticle Watermark */}
              <div className="pointer-events-none absolute bottom-3 left-3 rounded bg-black/60 px-2.5 py-1 text-[10px] font-mono text-cyan-300/80">
                {selectedCamera?.name} // {selectedCamera?.location}
              </div>
            </div>

            {/* Bottom Action Bar */}
            <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-800/80 bg-[#0a0f17]/95 px-4 py-3">
              <div className="flex flex-wrap items-center gap-2">
                <button
                  disabled={!isRunning}
                  onClick={handlePauseToggle}
                  className="flex items-center gap-1.5 rounded-lg border border-slate-700 bg-[#101724] px-3 py-1.5 text-xs font-mono text-slate-200 hover:border-cyan-500/40 disabled:opacity-40"
                >
                  {isPaused ? <Play className="h-3.5 w-3.5 text-emerald-400" /> : <Pause className="h-3.5 w-3.5 text-amber-400" />}
                  {isPaused ? 'Resume AI' : 'Pause AI'}
                </button>

                <button
                  disabled={!isRunning}
                  onClick={handleScreenshot}
                  className="flex items-center gap-1.5 rounded-lg border border-slate-700 bg-[#101724] px-3 py-1.5 text-xs font-mono text-slate-200 hover:border-cyan-500/40 disabled:opacity-40"
                >
                  <Camera className="h-3.5 w-3.5 text-cyan-400" />
                  Screenshot
                </button>

                <button
                  disabled={!isRunning}
                  onClick={handleRecordingToggle}
                  className={`flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-mono disabled:opacity-40 ${
                    isRecording
                      ? 'border-red-500/50 bg-red-500/15 text-red-300'
                      : 'border-slate-700 bg-[#101724] text-slate-200 hover:border-cyan-500/40'
                  }`}
                >
                  <Video className="h-3.5 w-3.5" />
                  {isRecording ? 'Stop Recording' : 'Record Video'}
                </button>
              </div>

              <div className="flex flex-wrap items-center gap-1.5">
                {OPTICAL_FILTERS.map((f) => (
                  <button
                    key={f.id}
                    onClick={() => setOpticalFilter(f.id)}
                    className={`rounded-md px-2.5 py-1 text-[11px] font-mono transition ${
                      opticalFilter === f.id
                        ? 'border border-cyan-500/40 bg-cyan-500/15 text-cyan-300'
                        : 'border border-slate-800 text-slate-400 hover:text-white'
                    }`}
                  >
                    {f.label}
                  </button>
                ))}
              </div>
            </div>
          </div>

          {/* Overlay Toggles Bar */}
          <div className="tactical-panel flex flex-wrap items-center gap-4 rounded-xl px-4 py-3 text-xs font-mono">
            <span className="text-slate-400 uppercase">HUD Layers:</span>
            {[
              { label: 'Objects & Tracks', state: showObjects, setter: setShowObjects },
              { label: 'Face Recognition', state: showFaces, setter: setShowFaces },
              { label: 'Weapon Alerts', state: showWeapons, setter: setShowWeapons },
              { label: 'Pose Skeletons', state: showPoses, setter: setShowPoses },
            ].map((item) => (
              <label key={item.label} className="flex cursor-pointer items-center gap-2 text-slate-200">
                <input
                  type="checkbox"
                  checked={item.state}
                  onChange={(e) => item.setter(e.target.checked)}
                  className="accent-cyan-400"
                />
                <span>{item.label}</span>
              </label>
            ))}
          </div>
        </div>

        {/* Right Column: Restricted Zones & Live Detection Inspector */}
        <div className="space-y-5 xl:col-span-4">
          {/* Virtual Restricted Zones */}
          <div className="tactical-panel rounded-xl p-4">
            <div className="mb-3 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Crosshair className="h-4 w-4 text-cyan-400" />
                <h2 className="text-sm font-bold uppercase tracking-wider text-white">Restricted Zones</h2>
              </div>
              {!isDrawingZone ? (
                <button
                  onClick={() => {
                    setIsDrawingZone(true);
                    setDraftPoints([]);
                  }}
                  className="rounded-md border border-cyan-500/30 bg-cyan-500/10 px-2.5 py-1 text-xs font-mono text-cyan-300 hover:bg-cyan-500/20"
                >
                  + Draw Zone
                </button>
              ) : (
                <button
                  onClick={() => {
                    setIsDrawingZone(false);
                    setDraftPoints([]);
                  }}
                  className="rounded-md border border-slate-700 px-2.5 py-1 text-xs font-mono text-slate-300"
                >
                  Cancel
                </button>
              )}
            </div>

            {isDrawingZone && (
              <div className="mb-3 space-y-2 rounded-lg border border-cyan-500/30 bg-cyan-500/5 p-3 text-xs">
                <p className="font-mono text-cyan-200">
                  Click 3+ points directly on the video feed ({draftPoints.length} selected).
                </p>
                <input
                  type="text"
                  value={newZoneName}
                  onChange={(e) => setNewZoneName(e.target.value)}
                  placeholder="Zone Name"
                  className="w-full rounded border border-slate-700 bg-[#0d1420] px-2.5 py-1.5 text-xs text-white"
                />
                <button
                  disabled={draftPoints.length < 3}
                  onClick={handleSaveZone}
                  className="flex w-full items-center justify-center gap-1.5 rounded bg-cyan-500 py-1.5 font-mono font-bold text-slate-950 disabled:opacity-40"
                >
                  <Check className="h-3.5 w-3.5" />
                  Save & Arm Zone
                </button>
              </div>
            )}

            <div className="space-y-2">
              {(selectedCamera?.zones || []).map((z) => (
                <div
                  key={z.id}
                  className="flex items-center justify-between rounded-lg border border-slate-800 bg-[#0b111b] px-3 py-2 text-xs"
                >
                  <div>
                    <div className="font-semibold text-slate-200">{z.name}</div>
                    <div className="text-[10px] font-mono text-slate-400">
                      {z.trigger_for_unknown_only ? 'Unknown Persons Only' : 'All Unauthorized'}
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => handleToggleZone(z)}
                      className={`rounded px-2 py-1 text-[10px] font-mono ${
                        z.is_active
                          ? 'bg-red-500/20 text-red-300 border border-red-500/30'
                          : 'bg-slate-800 text-slate-400'
                      }`}
                    >
                      {z.is_active ? 'ARMED' : 'OFF'}
                    </button>
                    <button onClick={() => handleDeleteZone(z.id)} className="text-slate-500 hover:text-red-400">
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Live AI Telemetry Readout */}
          <div className="tactical-panel rounded-xl p-4">
            <div className="mb-3 flex items-center gap-2">
              <Shield className="h-4 w-4 text-cyan-400" />
              <h2 className="text-sm font-bold uppercase tracking-wider text-white">Live Detections</h2>
            </div>

            <div className="space-y-3 text-xs font-mono">
              <div>
                <div className="mb-1 text-[11px] text-slate-400">WEAPONS ({dets.weapons.length})</div>
                {dets.weapons.length === 0 ? (
                  <p className="text-slate-500">No weapons detected</p>
                ) : (
                  dets.weapons.map((w, i) => (
                    <div key={i} className="mb-1 rounded border border-red-500/40 bg-red-500/15 px-2.5 py-1.5 text-red-200">
                      {w.label} — {(w.confidence * 100).toFixed(1)}%
                    </div>
                  ))
                )}
              </div>

              <div>
                <div className="mb-1 text-[11px] text-slate-400">FACES ({dets.faces.length})</div>
                {dets.faces.length === 0 ? (
                  <p className="text-slate-500">No faces in view</p>
                ) : (
                  dets.faces.map((f, i) => (
                    <div
                      key={i}
                      className={`mb-1 flex justify-between rounded border px-2.5 py-1.5 ${
                        f.status === 'KNOWN'
                          ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300'
                          : 'border-amber-500/30 bg-amber-500/10 text-amber-300'
                      }`}
                    >
                      <span>{f.name}</span>
                      <span>{f.status === 'KNOWN' ? `${(f.similarity * 100).toFixed(0)}%` : 'UNKNOWN'}</span>
                    </div>
                  ))
                )}
              </div>

              <div>
                <div className="mb-1 text-[11px] text-slate-400">TRACKED OBJECTS ({dets.objects.length})</div>
                <div className="max-h-40 space-y-1 overflow-y-auto">
                  {dets.objects.length === 0 ? (
                    <p className="text-slate-500">No objects tracked</p>
                  ) : (
                    dets.objects.map((o, i) => (
                      <div key={i} className="flex justify-between rounded bg-[#0b111b] px-2.5 py-1 text-slate-300">
                        <span>
                          {o.label.toUpperCase()} {o.track_id != null ? `#${o.track_id}` : ''}
                        </span>
                        <span className="text-cyan-300">{(o.confidence * 100).toFixed(0)}%</span>
                      </div>
                    ))
                  )}
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Add Camera Modal */}
      {showAddCam && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm">
          <div className="tactical-panel w-full max-w-md rounded-xl p-6">
            <div className="mb-4 flex items-center justify-between">
              <h3 className="text-base font-bold text-white">Add External / CCTV Camera</h3>
              <button onClick={() => setShowAddCam(false)} className="text-slate-400 hover:text-white">
                <X className="h-4 w-4" />
              </button>
            </div>
            <form onSubmit={handleAddCamera} className="space-y-3 text-xs">
              <div>
                <label className="mb-1 block font-mono text-slate-400">Camera Name</label>
                <input
                  required
                  value={newCam.name}
                  onChange={(e) => setNewCam({ ...newCam, name: e.target.value })}
                  placeholder="CAM-02 // USB Gate Sensor"
                  className="w-full rounded-lg border border-slate-700 bg-[#0d1420] px-3 py-2 text-white"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="mb-1 block font-mono text-slate-400">Type</label>
                  <select
                    value={newCam.camera_type}
                    onChange={(e) => setNewCam({ ...newCam, camera_type: e.target.value })}
                    className="w-full rounded-lg border border-slate-700 bg-[#0d1420] px-3 py-2 text-white"
                  >
                    <option value="webcam">Built-in Webcam</option>
                    <option value="usb">External USB</option>
                    <option value="rtsp">RTSP / CCTV</option>
                    <option value="ip">HTTP / IP Stream</option>
                  </select>
                </div>
                <div>
                  <label className="mb-1 block font-mono text-slate-400">Source (Index or URL)</label>
                  <input
                    required
                    value={newCam.source}
                    onChange={(e) => setNewCam({ ...newCam, source: e.target.value })}
                    placeholder="0, 1, or rtsp://..."
                    className="w-full rounded-lg border border-slate-700 bg-[#0d1420] px-3 py-2 font-mono text-white"
                  />
                </div>
              </div>
              <div>
                <label className="mb-1 block font-mono text-slate-400">Location</label>
                <input
                  required
                  value={newCam.location}
                  onChange={(e) => setNewCam({ ...newCam, location: e.target.value })}
                  className="w-full rounded-lg border border-slate-700 bg-[#0d1420] px-3 py-2 text-white"
                />
              </div>
              <button type="submit" className="w-full rounded-lg bg-cyan-500 py-2.5 font-bold text-slate-950 hover:bg-cyan-400">
                Save Camera Configuration
              </button>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
