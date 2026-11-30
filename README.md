# SENTINEL AI
### AI-Powered Smart Security Camera & Intelligent Threat Detection Platform

SENTINEL AI is a full-stack, real-time computer vision surveillance and threat intelligence platform built with **React.js (Vite + Tailwind CSS + Framer Motion + Recharts + Socket.IO)** and **Python FastAPI + OpenCV + YOLOv8 + ByteTrack + InsightFace + SQLAlchemy**.

---

## Core Capabilities

- **Live Laptop Webcam & Multi-Camera Architecture**: Real-time OpenCV `CAP_DSHOW` webcam streaming over Socket.IO (with MJPEG HTTP fallback), FPS & AI inference latency HUD, start/stop, pause/resume, fullscreen, manual screenshots, video recording (`.mp4`), optical filters (`HD`, `Night IR`, `Thermal`, `Mono`), and extensible support for USB/RTSP/IP cameras.
- **YOLOv8 Object Detection & ByteTrack Tracking**: Real-time detection of 80 COCO object classes with persistent track IDs, dwell-time calculation, and speed estimation.
- **Dedicated Weapon Detection**: Integrates `Subh775/Threat-Detection-YOLOv8n` (`models/weapon_yolov8n.pt`) with documented classes (`Gun`, `knife`, `grenade`, `explosion`) — triggers immediate CRITICAL alerts, evidence snapshots, and SMS notifications.
- **InsightFace Biometric Recognition**: Generates 512-D normalized embeddings (`buffalo_sc`) for Known Persons (via photo upload or live webcam capture) and distinguishes `KNOWN` vs `UNKNOWN` faces with configurable similarity thresholds and alert-on-sight / zone-exemption rules.
- **Pose & Suspicious Activity Detection**: Uses `yolov8n-pose.pt` keypoints + ByteTrack temporal analysis + point-in-polygon ray-casting to detect falls, close-proximity fighting/aggression, rapid running, loitering, crowd formation, repeated zone entry attempts, and after-hours presence.
- **Virtual Restricted Zones**: Draw arbitrary polygon zones directly on the live video feed, toggle arm/disarm, and trigger intrusion alerts with automatic evidence capture.
- **Authentication & SMS Gateway**: Mobile number login (`+91` default) with SMS OTP verification, password login, registration, account recovery, JWT auth, and Twilio SMS alert integration (with clearly marked Development Mock Mode when Twilio credentials are omitted).
- **SOC Dashboard, Evidence Gallery & Reports**: DB-backed analytics with Today / 7d / 30d / Custom filters, Smart Alert Center drawer, CSV & PDF incident report export, privacy mode, and CPU/RAM/AI health diagnostics.

---

## Windows 11 Quickstart

### 1. Backend Setup
```powershell
cd C:\Users\aayus\.gemini\antigravity\scratch\sentinel-ai\backend
copy .env.example .env
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 2. Frontend Setup
```powershell
cd C:\Users\aayus\.gemini\antigravity\scratch\sentinel-ai\frontend
npm install
npm run dev
```

Or run both simultaneously using the included launcher:
```powershell
cd C:\Users\aayus\.gemini\antigravity\scratch\sentinel-ai
powershell -ExecutionPolicy Bypass -File .\start_sentinel.ps1
```

Open **[http://localhost:5173](http://localhost:5173)** in your browser.

### Default Operator Account (Development Seed)
- **Country Code:** `+91`
- **Mobile:** `9999999999`
- **Password:** `Sentinel@2026`
- Or register your own mobile number and use **OTP Login** (in development mock mode, the generated 6-digit OTP is displayed on screen).

---

## Running Automated Tests
```powershell
cd C:\Users\aayus\.gemini\antigravity\scratch\sentinel-ai\backend
pytest -v tests/
```
