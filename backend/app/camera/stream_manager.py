"""
Real-time OpenCV Camera Stream & Asynchronous AI Inference Manager.
Separates frame capture from AI inference so the FastAPI event loop never blocks.
"""

import asyncio
import base64
from datetime import datetime
from pathlib import Path
import threading
import time
from typing import Any, Dict, List, Optional
import cv2
import numpy as np

from app.ai.activity_detection import ActivityDetector
from app.ai.model_manager import model_manager
from app.ai.object_tracking import ObjectTrackManager
from app.core.config import get_settings
from app.core.logging_config import logger
from app.database.base import SessionLocal
from app.models.entities import (
    ActivityLog,
    Camera,
    DetectionSettings,
    EvidenceImage,
    FaceEmbedding,
    RegisteredPerson,
    RestrictedZone,
)
from app.services.alert_service import record_detection_event, save_evidence_frame


class CameraWorker:
    def __init__(self, camera_id: int, source: str, width: int = 640, height: int = 480, target_fps: int = 24):
        self.camera_id = camera_id
        self.source = source
        self.width = width
        self.height = height
        self.target_fps = max(5, min(60, target_fps))

        self.running = False
        self.paused = False
        self.status = "OFFLINE"
        self.fps = 0.0
        self.inference_ms = 0.0
        self.last_error: Optional[str] = None

        self._frame_lock = threading.Lock()
        self._latest_frame: Optional[np.ndarray] = None
        self._latest_annotated_jpeg: Optional[bytes] = None
        self._latest_detections: Dict[str, Any] = {
            "objects": [],
            "faces": [],
            "weapons": [],
            "poses": [],
            "triggered_zones": [],
        }

        self._cap: Optional[cv2.VideoCapture] = None
        self._capture_thread: Optional[threading.Thread] = None
        self._inference_thread: Optional[threading.Thread] = None

        self._track_manager = ObjectTrackManager()
        self._activity_detector = ActivityDetector()

        # Video recording state
        self.is_recording = False
        self._video_writer: Optional[cv2.VideoWriter] = None
        self._recording_path: Optional[str] = None

        # Callback to push Socket.IO messages onto asyncio loop
        self.emit_fn = None

    def start(self, emit_fn=None):
        if self.running:
            return
        self.emit_fn = emit_fn
        self.running = True
        self.paused = False
        self.status = "CONNECTING"
        self.last_error = None

        self._capture_thread = threading.Thread(target=self._capture_loop, daemon=True, name=f"cam-cap-{self.camera_id}")
        self._inference_thread = threading.Thread(target=self._inference_loop, daemon=True, name=f"cam-ai-{self.camera_id}")
        self._capture_thread.start()
        self._inference_thread.start()
        logger.info("CameraWorker %s started (source=%s)", self.camera_id, self.source)

    def stop(self):
        self.running = False
        self.stop_recording()
        if self._capture_thread and self._capture_thread.is_alive():
            self._capture_thread.join(timeout=2.0)
        if self._inference_thread and self._inference_thread.is_alive():
            self._inference_thread.join(timeout=2.0)
        if self._cap is not None:
            try:
                self._cap.release()
            except Exception:
                pass
            self._cap = None
        self.status = "OFFLINE"
        self.fps = 0.0
        self._update_db_status("OFFLINE", is_active=False, is_paused=False)
        logger.info("CameraWorker %s stopped", self.camera_id)

    def set_paused(self, paused: bool):
        self.paused = paused
        self.status = "PAUSED" if paused else "ONLINE"
        self._update_db_status(self.status, is_active=True, is_paused=paused)

    def _open_capture(self) -> Optional[cv2.VideoCapture]:
        src: Any = int(self.source) if self.source.isdigit() else self.source
        # On Windows, CAP_DSHOW is significantly faster & more reliable for local webcams
        if isinstance(src, int):
            cap = cv2.VideoCapture(src, cv2.CAP_DSHOW)
            if not cap.isOpened():
                cap = cv2.VideoCapture(src)
        else:
            cap = cv2.VideoCapture(src)

        if cap and cap.isOpened():
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
            cap.set(cv2.CAP_PROP_FPS, self.target_fps)
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            return cap
        return None

    def _update_db_status(self, status: str, is_active: bool, is_paused: bool):
        db = SessionLocal()
        try:
            cam = db.query(Camera).filter(Camera.id == self.camera_id).first()
            if cam:
                cam.status = status
                cam.is_active = is_active
                cam.is_paused = is_paused
                db.commit()
        except Exception as exc:
            logger.debug("Failed updating camera status in DB: %s", exc)
        finally:
            db.close()

    def _capture_loop(self):
        frame_count = 0
        fps_timer = time.time()
        reconnect_delay = 1.5

        while self.running:
            if self._cap is None or not self._cap.isOpened():
                self._cap = self._open_capture()
                if self._cap is None:
                    self.status = "ERROR"
                    self.last_error = f"Unable to open camera source '{self.source}'. Check webcam permissions/connection."
                    self._update_db_status("ERROR", is_active=True, is_paused=self.paused)
                    time.sleep(reconnect_delay)
                    continue
                self.status = "PAUSED" if self.paused else "ONLINE"
                self.last_error = None
                self._update_db_status(self.status, is_active=True, is_paused=self.paused)

            ok, frame = self._cap.read()
            if not ok or frame is None:
                logger.warning("Camera %s lost frame; attempting reconnect...", self.camera_id)
                self._cap.release()
                self._cap = None
                self.status = "RECONNECTING"
                time.sleep(0.5)
                continue

            with self._frame_lock:
                self._latest_frame = frame

            if self.is_recording and self._video_writer is not None:
                try:
                    self._video_writer.write(frame)
                except Exception as exc:
                    logger.error("Recording write error: %s", exc)

            frame_count += 1
            now = time.time()
            if now - fps_timer >= 1.0:
                self.fps = round(frame_count / (now - fps_timer), 1)
                frame_count = 0
                fps_timer = now

            time.sleep(max(0.005, 1.0 / self.target_fps))

    def _draw_overlays(
        self,
        frame: np.ndarray,
        objects: List[Dict],
        faces: List[Dict],
        weapons: List[Dict],
        zones: List[Dict],
        triggered_zones: List[int],
    ) -> np.ndarray:
        canvas = frame.copy()
        h, w = canvas.shape[:2]

        # Restricted zones
        for z in zones:
            if not z.get("is_active", True):
                continue
            pts = np.array([[int(p["x"] * w), int(p["y"] * h)] for p in z.get("polygon_points", [])], dtype=np.int32)
            if len(pts) >= 3:
                is_trig = z["id"] in triggered_zones
                color = (0, 0, 255) if is_trig else (239, 68, 68)
                overlay = canvas.copy()
                cv2.fillPoly(overlay, [pts], color)
                cv2.addWeighted(overlay, 0.18 if is_trig else 0.08, canvas, 0.82 if is_trig else 0.92, 0, canvas)
                cv2.polylines(canvas, [pts], True, color, 2)
                cv2.putText(canvas, z["name"], (pts[0][0], max(18, pts[0][1] - 6)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

        # Objects
        for obj in objects:
            x1, y1, x2, y2 = obj["bbox_px"]
            tid = f" #{obj['track_id']}" if obj.get("track_id") is not None else ""
            text = f"{obj['label'].upper()}{tid} {obj['confidence']*100:.0f}%"
            cv2.rectangle(canvas, (x1, y1), (x2, y2), (242, 200, 30), 2)
            cv2.putText(canvas, text, (x1, max(16, y1 - 6)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (242, 200, 30), 2)

        # Faces
        for face in faces:
            x1, y1, x2, y2 = face["bbox_px"]
            is_known = face["status"] == "KNOWN"
            color = (60, 220, 120) if is_known else (0, 165, 255)
            tag = f"{face['name']} ({face['similarity']*100:.0f}%)" if is_known else "UNKNOWN"
            cv2.rectangle(canvas, (x1, y1), (x2, y2), color, 2)
            cv2.putText(canvas, tag, (x1, min(h - 8, y2 + 18)), cv2.FONT_HERSHEY_SIMPLEX, 0.52, color, 2)

        # Weapons
        for wp in weapons:
            x1, y1, x2, y2 = wp["bbox_px"]
            tag = f"WEAPON: {wp['label'].upper()} {wp['confidence']*100:.0f}%"
            cv2.rectangle(canvas, (x1, y1), (x2, y2), (0, 0, 255), 3)
            cv2.putText(canvas, tag, (x1, max(20, y1 - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

        return canvas

    def _load_runtime_context(self):
        db = SessionLocal()
        try:
            s = db.query(DetectionSettings).first()
            settings_dict = {
                "object_confidence": s.object_confidence if s else 0.45,
                "weapon_confidence": s.weapon_confidence if s else 0.55,
                "face_similarity_threshold": s.face_similarity_threshold if s else 0.45,
                "loitering_seconds": s.loitering_seconds if s else 8.0,
                "fall_angle_threshold": s.fall_angle_threshold if s else 55.0,
                "motion_spike_threshold": s.motion_spike_threshold if s else 85.0,
                "crowd_count_threshold": s.crowd_count_threshold if s else 4,
                "frame_skip": s.frame_skip if s else 2,
                "enable_object_detection": s.enable_object_detection if s else True,
                "enable_face_recognition": s.enable_face_recognition if s else True,
                "enable_weapon_detection": s.enable_weapon_detection if s else True,
                "enable_activity_detection": s.enable_activity_detection if s else True,
                "enable_restricted_zones": s.enable_restricted_zones if s else True,
                "privacy_mode": s.privacy_mode if s else False,
                "monitoring_schedule_enabled": s.monitoring_schedule_enabled if s else False,
                "after_hours_start": s.after_hours_start if s else "22:00",
                "after_hours_end": s.after_hours_end if s else "06:00",
            }
            zones = [
                {
                    "id": z.id,
                    "name": z.name,
                    "polygon_points": z.polygon_points,
                    "is_active": z.is_active,
                    "trigger_for_unknown_only": z.trigger_for_unknown_only,
                    "color": z.color,
                }
                for z in db.query(RestrictedZone).filter(RestrictedZone.camera_id == self.camera_id).all()
            ]
            return settings_dict, zones
        finally:
            db.close()

    def _inference_loop(self):
        cycle = 0
        last_ctx_refresh = 0.0
        settings_dict, zones = self._load_runtime_context()

        while self.running:
            now = time.time()
            if now - last_ctx_refresh > 2.5:
                settings_dict, zones = self._load_runtime_context()
                last_ctx_refresh = now

            with self._frame_lock:
                frame = None if self._latest_frame is None else self._latest_frame.copy()

            if frame is None:
                time.sleep(0.05)
                continue

            if self.paused or settings_dict.get("privacy_mode"):
                # Send raw frame when paused/privacy mode without running AI alerts
                ok, buf = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 75])
                if ok:
                    self._latest_annotated_jpeg = buf.tobytes()
                    self._emit_frame_update(buf.tobytes(), [], [], [], [], [])
                time.sleep(0.1)
                continue

            cycle += 1
            frame_skip = max(1, int(settings_dict.get("frame_skip", 2)))
            t0 = time.perf_counter()

            objects: List[Dict] = []
            faces: List[Dict] = []
            weapons: List[Dict] = []
            poses: List[Dict] = []
            triggered_zones: List[int] = []
            pending_events: List[Dict] = []

            if cycle % frame_skip == 0 or cycle == 1:
                # 1. Object Detection + ByteTrack
                if settings_dict["enable_object_detection"]:
                    obj_det = model_manager.get_object_detector()
                    if obj_det:
                        objects = obj_det.detect_and_track(frame, conf=settings_dict["object_confidence"], use_tracking=True)
                        tracks = self._track_manager.update(objects, now=now)
                    else:
                        tracks = self._track_manager.tracks
                else:
                    tracks = self._track_manager.tracks

                # 2. Dedicated Weapon Detection
                if settings_dict["enable_weapon_detection"]:
                    wp_det = model_manager.get_weapon_detector()
                    if wp_det:
                        weapons = wp_det.detect(frame, conf=settings_dict["weapon_confidence"])
                        for wp in weapons:
                            pending_events.append(
                                {
                                    "event_type": "WEAPON_DETECTED",
                                    "category": "weapon",
                                    "severity": "CRITICAL",
                                    "label": f"Weapon Detected: {wp['label']}",
                                    "confidence": wp["confidence"],
                                    "description": f"Dedicated threat model detected {wp['label']} with {wp['confidence']*100:.1f}% confidence.",
                                }
                            )

                # 3. Face Recognition (run every 2nd inference step to keep CPU snappy)
                if settings_dict["enable_face_recognition"] and (cycle % (frame_skip * 2) == 0 or cycle == 1):
                    face_rec = model_manager.get_face_recognizer()
                    if face_rec:
                        faces = face_rec.recognize_faces(frame, similarity_threshold=settings_dict["face_similarity_threshold"])
                        for f in faces:
                            if f["status"] == "KNOWN":
                                if f.get("alert_on_sight"):
                                    pending_events.append(
                                        {
                                            "event_type": "KNOWN_ALERT_EXCEPTION",
                                            "category": "face",
                                            "severity": "HIGH",
                                            "label": f"Watchlist / Alert-On-Sight: {f['name']}",
                                            "confidence": f["similarity"],
                                            "person_id": f["person_id"],
                                            "person_name": f["name"],
                                            "is_known_person": True,
                                            "description": f"Registered person '{f['name']}' configured for alert-on-sight was detected.",
                                        }
                                    )
                                else:
                                    # Log known recognition passively without raising intrusion alarm
                                    pending_events.append(
                                        {
                                            "event_type": "KNOWN_PERSON",
                                            "category": "face",
                                            "severity": "LOW",
                                            "label": f"Known Person: {f['name']}",
                                            "confidence": f["similarity"],
                                            "person_id": f["person_id"],
                                            "person_name": f["name"],
                                            "is_known_person": True,
                                            "description": f"Identified registered person '{f['name']}' ({f['category']}).",
                                        }
                                    )
                else:
                    faces = self._latest_detections.get("faces", [])

                # 4. Pose Estimation & Suspicious Activity + Restricted Zones
                if settings_dict["enable_activity_detection"]:
                    if cycle % (frame_skip * 2) == 0 or cycle == 1:
                        pose_model = model_manager.get_pose_estimator()
                        poses, pose_anomalies = self._activity_detector.analyze_pose(
                            pose_model, frame, fall_angle_threshold=settings_dict["fall_angle_threshold"], now=now
                        )
                        pending_events.extend(pose_anomalies)
                    else:
                        poses = self._latest_detections.get("poses", [])

                    spatial_events, triggered_zones = self._activity_detector.analyze_spatial_and_temporal(
                        detections=objects,
                        tracks=tracks,
                        faces=faces,
                        zones=zones,
                        settings_dict=settings_dict,
                        now=now,
                    )
                    pending_events.extend(spatial_events)

                self.inference_ms = round((time.perf_counter() - t0) * 1000.0, 1)
                self._latest_detections = {
                    "objects": objects,
                    "faces": faces,
                    "weapons": weapons,
                    "poses": poses,
                    "triggered_zones": triggered_zones,
                }
            else:
                objects = self._latest_detections["objects"]
                faces = self._latest_detections["faces"]
                weapons = self._latest_detections["weapons"]
                poses = self._latest_detections["poses"]
                triggered_zones = self._latest_detections["triggered_zones"]

            annotated = self._draw_overlays(frame, objects, faces, weapons, zones, triggered_zones)

            # Persist any triggered events + capture evidence frame
            if pending_events:
                db = SessionLocal()
                try:
                    for ev in pending_events:
                        ev_frame = annotated if ev["event_type"] != "KNOWN_PERSON" else None
                        record_detection_event(
                            db=db,
                            camera_id=self.camera_id,
                            event_data=ev,
                            frame_bgr=ev_frame,
                            emit_callback=self.emit_fn,
                        )
                finally:
                    db.close()

            ok, buf = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 75])
            ok_ann, buf_ann = cv2.imencode(".jpg", annotated, [int(cv2.IMWRITE_JPEG_QUALITY), 75])
            if ok_ann:
                self._latest_annotated_jpeg = buf_ann.tobytes()
            if ok:
                # Send raw frame + structured metadata so React HUD renders crisp vector overlays & zones
                self._emit_frame_update(buf.tobytes(), objects, faces, weapons, poses, triggered_zones)

            time.sleep(0.03)

    def _emit_frame_update(self, jpeg_bytes: bytes, objects, faces, weapons, poses, triggered_zones):
        if not self.emit_fn:
            return
        b64 = base64.b64encode(jpeg_bytes).decode("ascii")
        payload = {
            "camera_id": self.camera_id,
            "status": self.status,
            "fps": self.fps,
            "inference_ms": self.inference_ms,
            "is_recording": self.is_recording,
            "paused": self.paused,
            "error": self.last_error,
            "timestamp": datetime.now().isoformat(),
            "frame_b64": b64,
            "detections": {
                "objects": objects,
                "faces": faces,
                "weapons": weapons,
                "poses": poses,
                "triggered_zones": triggered_zones,
            },
        }
        try:
            self.emit_fn("camera_frame", payload)
        except Exception:
            pass

    def get_latest_frame_bgr(self) -> Optional[np.ndarray]:
        with self._frame_lock:
            return None if self._latest_frame is None else self._latest_frame.copy()

    def get_latest_jpeg(self) -> Optional[bytes]:
        return self._latest_annotated_jpeg

    def capture_screenshot(self) -> Optional[Dict[str, Any]]:
        frame = self.get_latest_frame_bgr()
        if frame is None:
            return None
        url_path, filename = save_evidence_frame(frame, prefix=f"cam{self.camera_id}_snap")
        db = SessionLocal()
        try:
            img = EvidenceImage(
                camera_id=self.camera_id,
                file_path=url_path,
                file_name=filename,
                capture_type="manual_snapshot",
                label=f"Manual Capture CAM-{self.camera_id:02d}",
                confidence=1.0,
            )
            db.add(img)
            db.add(
                ActivityLog(
                    action="MANUAL_SCREENSHOT",
                    actor="OPERATOR",
                    details=f"Captured manual snapshot from camera #{self.camera_id}: {filename}",
                    severity="INFO",
                )
            )
            db.commit()
            db.refresh(img)
            return {"id": img.id, "file_path": img.file_path, "file_name": img.file_name}
        finally:
            db.close()

    def start_recording(self) -> Optional[str]:
        if self.is_recording:
            return self._recording_path
        frame = self.get_latest_frame_bgr()
        h, w = frame.shape[:2] if frame is not None else (self.height, self.width)
        settings = get_settings()
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        fname = f"cam{self.camera_id}_{ts}.mp4"
        full_path = Path(settings.RECORDINGS_DIR) / fname
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        writer = cv2.VideoWriter(str(full_path), fourcc, float(min(self.target_fps, 20)), (w, h))
        if not writer.isOpened():
            return None
        self._video_writer = writer
        self._recording_path = f"/media/recordings/{fname}"
        self.is_recording = True
        return self._recording_path

    def stop_recording(self) -> Optional[str]:
        self.is_recording = False
        if self._video_writer is not None:
            try:
                self._video_writer.release()
            except Exception:
                pass
            self._video_writer = None
        path = self._recording_path
        self._recording_path = None
        return path


class StreamManager:
    def __init__(self):
        self.workers: Dict[int, CameraWorker] = {}
        self._lock = threading.Lock()
        self.sio = None
        self.loop: Optional[asyncio.AbstractEventLoop] = None

    def bind_socketio(self, sio, loop: asyncio.AbstractEventLoop):
        self.sio = sio
        self.loop = loop

    def emit_sync(self, event_name: str, payload: dict):
        if self.sio and self.loop and not self.loop.is_closed():
            asyncio.run_coroutine_threadsafe(self.sio.emit(event_name, payload), self.loop)

    def start_camera(self, camera: Camera) -> CameraWorker:
        with self._lock:
            worker = self.workers.get(camera.id)
            if worker and worker.running:
                return worker
            worker = CameraWorker(
                camera_id=camera.id,
                source=camera.source,
                width=camera.resolution_width,
                height=camera.resolution_height,
                target_fps=camera.target_fps,
            )
            self.workers[camera.id] = worker
            worker.start(emit_fn=self.emit_sync)
            return worker

    def stop_camera(self, camera_id: int):
        with self._lock:
            worker = self.workers.get(camera_id)
            if worker:
                worker.stop()

    def get_worker(self, camera_id: int) -> Optional[CameraWorker]:
        return self.workers.get(camera_id)

    def stop_all(self):
        with self._lock:
            for worker in list(self.workers.values()):
                worker.stop()


stream_manager = StreamManager()


def sync_face_gallery_from_db():
    """Load all registered face embeddings from DB into the InsightFace recognizer."""
    db = SessionLocal()
    try:
        face_rec = model_manager.get_face_recognizer()
        if not face_rec:
            return 0
        rows = (
            db.query(FaceEmbedding, RegisteredPerson)
            .join(RegisteredPerson, FaceEmbedding.person_id == RegisteredPerson.id)
            .all()
        )
        gallery = []
        for emb_row, person in rows:
            vec = np.frombuffer(emb_row.embedding_bytes, dtype=np.float32).copy()
            gallery.append(
                {
                    "person_id": person.id,
                    "name": person.name,
                    "category": person.category,
                    "alert_on_sight": person.alert_on_sight,
                    "restricted_zone_exempt": person.restricted_zone_exempt,
                    "embedding": vec,
                }
            )
        face_rec.refresh_gallery(gallery)
        return len(gallery)
    finally:
        db.close()
