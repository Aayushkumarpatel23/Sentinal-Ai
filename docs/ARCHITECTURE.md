# SENTINEL AI Architecture

```
+-------------------------------------------------------------------+
|                        React.js Frontend                          |
|  Vite + Tailwind + Framer Motion + Recharts + Socket.IO Client    |
|  - Tactical HUD & Polygon Zone Drawing (ZoneCanvas)               |
|  - Live Surveillance, Known Persons, Events, Evidence, Analytics  |
+-----------------------------+-------------------------------------+
                              | REST (JWT) + Socket.IO (/socket.io)
+-----------------------------v-------------------------------------+
|                    FastAPI + python-socketio ASGI                 |
|  - Auth (Mobile +91 OTP, JWT, Recovery)                           |
|  - Cameras, Zones, Persons, Events, Evidence, Reports, Settings   |
+-----------------------------+-------------------------------------+
                              |
          +-------------------+-------------------+
          |                                       |
+---------v------------------+      +-------------v-----------------+
| StreamManager / Workers    |      | SQLAlchemy ORM + Storage      |
| - OpenCV Capture Thread    |      | - SQLite (PostgreSQL-ready)   |
| - Async AI Inference Loop  |      | - storage/evidence/           |
|   * YOLOv8n + ByteTrack    |      | - storage/known_persons/      |
|   * Weapon YOLOv8n         |      | - storage/recordings/         |
|   * InsightFace buffalo_sc |      +-------------------------------+
|   * YOLOv8n-pose + Zones   |
+----------------------------+
```
