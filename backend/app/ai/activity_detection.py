"""
Suspicious Activity, Pose Estimation, Restricted Zone & Anomaly Detection Engine.
Uses YOLOv8n-pose keypoints + ByteTrack temporal trajectories + Ray-casting polygons.
"""

from collections import deque
from datetime import datetime
import math
import time
from typing import Any, Deque, Dict, List, Optional, Tuple
import numpy as np

from app.ai.object_tracking import TrackState


def point_in_polygon(px: float, py: float, polygon: List[Dict[str, float]]) -> bool:
    """Ray-casting point-in-polygon check for normalized [0..1] coordinates."""
    if len(polygon) < 3:
        return False
    inside = False
    n = len(polygon)
    j = n - 1
    for i in range(n):
        xi, yi = polygon[i]["x"], polygon[i]["y"]
        xj, yj = polygon[j]["x"], polygon[j]["y"]
        intersect = ((yi > py) != (yj > py)) and (px < (xj - xi) * (py - yi) / ((yj - yi) + 1e-9) + xi)
        if intersect:
            inside = not inside
        j = i
    return inside


def _is_within_after_hours(start_hhmm: str, end_hhmm: str, now_dt: Optional[datetime] = None) -> bool:
    now_dt = now_dt or datetime.now()
    try:
        sh, sm = map(int, start_hhmm.split(":"))
        eh, em = map(int, end_hhmm.split(":"))
    except Exception:
        return False
    now_mins = now_dt.hour * 60 + now_dt.minute
    start_mins = sh * 60 + sm
    end_mins = eh * 60 + em
    if start_mins <= end_mins:
        return start_mins <= now_mins <= end_mins
    return now_mins >= start_mins or now_mins <= end_mins


class ActivityDetector:
    """
    Combines YOLOv8-pose keypoints, ByteTrack kinematics, and spatial rules to detect:
    - Fall posture (torso inclination + horizontal aspect ratio across consecutive checks)
    - Fighting / physical aggression (close proximity + high upper-limb keypoint velocity)
    - Unusual running / sudden movement spike
    - Loitering beyond configured time
    - Crowd formation
    - Restricted zone intrusion & repeated boundary entry attempts
    - After-hours movement
    """

    def __init__(self):
        self.prev_wrist_positions: Dict[int, Tuple[Tuple[float, float], Tuple[float, float], float]] = {}
        self.fall_streak: Dict[int, int] = {}
        self.pose_history: Deque[List[Dict[str, Any]]] = deque(maxlen=15)

    def analyze_pose(
        self,
        pose_model,
        frame_bgr: np.ndarray,
        fall_angle_threshold: float = 55.0,
        now: Optional[float] = None,
    ) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """Run YOLOv8-pose and return (poses_for_overlay, pose_anomalies)."""
        ts = now or time.time()
        h, w = frame_bgr.shape[:2]
        poses_out: List[Dict[str, Any]] = []
        anomalies: List[Dict[str, Any]] = []

        if pose_model is None:
            return poses_out, anomalies

        results = pose_model.predict(source=frame_bgr, conf=0.45, verbose=False)
        if not results or results[0].keypoints is None or len(results[0].keypoints) == 0:
            return poses_out, anomalies

        r = results[0]
        kpts_xy = r.keypoints.xy.cpu().numpy()  # (N, 17, 2)
        kpts_conf = r.keypoints.conf.cpu().numpy() if r.keypoints.conf is not None else np.ones((len(kpts_xy), 17))
        boxes_xyxy = r.boxes.xyxy.cpu().numpy() if r.boxes is not None else []

        person_kinematics = []
        for idx, (pts, confs) in enumerate(zip(kpts_xy, kpts_conf)):
            if len(boxes_xyxy) <= idx:
                continue
            bx1, by1, bx2, by2 = [float(v) for v in boxes_xyxy[idx]]
            bw = max(bx2 - bx1, 1.0)
            bh = max(by2 - by1, 1.0)
            aspect = bw / bh

            # COCO keypoints: 5=L_shoulder, 6=R_shoulder, 9=L_wrist, 10=R_wrist, 11=L_hip, 12=R_hip
            norm_pts = [[round(float(x / w), 4), round(float(y / h), 4), round(float(c), 2)] for (x, y), c in zip(pts, confs)]
            poses_out.append({"person_idx": idx, "keypoints_norm": norm_pts})

            # Torso angle relative to vertical (0 deg = upright, 90 deg = horizontal)
            torso_angle = None
            if confs[5] > 0.35 and confs[6] > 0.35 and confs[11] > 0.35 and confs[12] > 0.35:
                sh_mid = ((pts[5][0] + pts[6][0]) / 2.0, (pts[5][1] + pts[6][1]) / 2.0)
                hip_mid = ((pts[11][0] + pts[12][0]) / 2.0, (pts[11][1] + pts[12][1]) / 2.0)
                dx = abs(sh_mid[0] - hip_mid[0])
                dy = abs(hip_mid[1] - sh_mid[1])
                torso_angle = math.degrees(math.atan2(dx, max(dy, 1e-3)))

            # Check fall: significant torso tilt + horizontal bbox + low vertical position
            if torso_angle is not None and torso_angle >= fall_angle_threshold and aspect >= 1.1:
                self.fall_streak[idx] = self.fall_streak.get(idx, 0) + 1
                if self.fall_streak[idx] >= 2:
                    anomalies.append(
                        {
                            "event_type": "FALL_DETECTED",
                            "category": "activity",
                            "severity": "HIGH",
                            "label": "Person Fall Detected",
                            "confidence": round(min(0.95, 0.65 + (torso_angle - fall_angle_threshold) / 100.0), 3),
                            "description": f"Pose estimation detected horizontal torso angle ({torso_angle:.1f} deg, aspect {aspect:.2f}) indicating a fall.",
                            "bbox_norm": [bx1 / w, by1 / h, bx2 / w, by2 / h],
                        }
                    )
            else:
                self.fall_streak[idx] = 0

            # Wrist velocity for aggression check
            lw = (float(pts[9][0] / w), float(pts[9][1] / h)) if confs[9] > 0.3 else None
            rw = (float(pts[10][0] / w), float(pts[10][1] / h)) if confs[10] > 0.3 else None
            wrist_speed = 0.0
            if idx in self.prev_wrist_positions and lw and rw:
                prev_lw, prev_rw, prev_ts = self.prev_wrist_positions[idx]
                dt = max(ts - prev_ts, 0.05)
                d_l = math.hypot(lw[0] - prev_lw[0], lw[1] - prev_lw[1]) / dt
                d_r = math.hypot(rw[0] - prev_rw[0], rw[1] - prev_rw[1]) / dt
                wrist_speed = max(d_l, d_r)
            if lw and rw:
                self.prev_wrist_positions[idx] = (lw, rw, ts)

            person_kinematics.append(
                {
                    "idx": idx,
                    "center": ((bx1 + bx2) / (2.0 * w), (by1 + by2) / (2.0 * h)),
                    "wrist_speed": wrist_speed,
                    "bbox_norm": [bx1 / w, by1 / h, bx2 / w, by2 / h],
                }
            )

        # Pairwise physical aggression / fighting heuristic:
        # Requires 2+ people in close proximity AND rapid upper-limb motion on at least one participant
        for i in range(len(person_kinematics)):
            for j in range(i + 1, len(person_kinematics)):
                p1, p2 = person_kinematics[i], person_kinematics[j]
                dist = math.hypot(p1["center"][0] - p2["center"][0], p1["center"][1] - p2["center"][1])
                peak_wrist = max(p1["wrist_speed"], p2["wrist_speed"])
                if dist < 0.22 and peak_wrist > 0.95:
                    anomalies.append(
                        {
                            "event_type": "FIGHTING",
                            "category": "activity",
                            "severity": "CRITICAL",
                            "label": "Potential Fighting / Physical Aggression",
                            "confidence": round(min(0.94, 0.62 + min(peak_wrist / 4.0, 0.32)), 3),
                            "description": f"Close-proximity altercation detected (separation {dist:.2f}, rapid limb velocity {peak_wrist:.2f}/s).",
                            "bbox_norm": p1["bbox_norm"],
                        }
                    )
                    break

        return poses_out, anomalies

    def analyze_spatial_and_temporal(
        self,
        detections: List[Dict[str, Any]],
        tracks: Dict[int, TrackState],
        faces: List[Dict[str, Any]],
        zones: List[Dict[str, Any]],
        settings_dict: Dict[str, Any],
        now: Optional[float] = None,
    ) -> Tuple[List[Dict[str, Any]], List[int]]:
        """
        Evaluate restricted zones, loitering, sudden running, crowd formation,
        repeated entry attempts, and after-hours movement.
        Returns (events_list, triggered_zone_ids).
        """
        ts = now or time.time()
        events: List[Dict[str, Any]] = []
        triggered_zones: List[int] = []

        person_dets = [d for d in detections if d["label"].lower() == "person"]

        # 1. Crowd formation check
        crowd_limit = int(settings_dict.get("crowd_count_threshold", 4))
        if len(person_dets) >= crowd_limit:
            events.append(
                {
                    "event_type": "CROWD_ANOMALY",
                    "category": "activity",
                    "severity": "MEDIUM",
                    "label": f"Unusual Crowd Formation ({len(person_dets)} persons)",
                    "confidence": 0.85,
                    "description": f"Detected {len(person_dets)} persons simultaneously, exceeding threshold of {crowd_limit}.",
                }
            )

        # Helper: associate person bbox with recognized face if overlapping
        def match_face_for_person(p_bbox):
            px1, py1, px2, py2 = p_bbox
            for f in faces:
                fx1, fy1, fx2, fy2 = f["bbox_norm"]
                fcx, fcy = (fx1 + fx2) / 2.0, (fy1 + fy2) / 2.0
                if px1 <= fcx <= px2 and py1 <= fcy <= py2:
                    return f
            return None

        # 2. Per-person / track checks
        motion_spike_thresh = float(settings_dict.get("motion_spike_threshold", 85.0))
        loiter_limit = float(settings_dict.get("loitering_seconds", 8.0))
        enable_zones = bool(settings_dict.get("enable_restricted_zones", True))
        after_hours_on = bool(settings_dict.get("monitoring_schedule_enabled", False))
        after_start = settings_dict.get("after_hours_start", "22:00")
        after_end = settings_dict.get("after_hours_end", "06:00")

        for p in person_dets:
            tid = p.get("track_id")
            track = tracks.get(tid) if tid is not None else None
            face = match_face_for_person(p["bbox_norm"])
            is_known = bool(face and face["status"] == "KNOWN")
            person_name = face["name"] if face else None
            person_id = face["person_id"] if face else None
            zone_exempt = bool(face and face.get("restricted_zone_exempt", True)) if is_known else False

            x1, y1, x2, y2 = p["bbox_norm"]
            foot_x = (x1 + x2) / 2.0
            foot_y = y2 - (y2 - y1) * 0.1  # lower-body anchor
            center_y = (y1 + y2) / 2.0

            # Sudden running / rapid movement
            if track and track.speed_norm_per_sec > motion_spike_thresh:
                events.append(
                    {
                        "event_type": "SUSPICIOUS_ACTIVITY",
                        "category": "activity",
                        "severity": "MEDIUM",
                        "label": "Unusual Rapid Movement / Running",
                        "confidence": p["confidence"],
                        "track_id": tid,
                        "person_id": person_id,
                        "person_name": person_name,
                        "is_known_person": is_known,
                        "description": f"Track #{tid} moving rapidly at {track.speed_norm_per_sec:.1f} units/s (threshold {motion_spike_thresh}).",
                    }
                )

            # After-hours movement
            if after_hours_on and _is_within_after_hours(after_start, after_end):
                if not (is_known and zone_exempt):
                    events.append(
                        {
                            "event_type": "AFTER_HOURS",
                            "category": "activity",
                            "severity": "HIGH",
                            "label": "After-Hours Movement Detected",
                            "confidence": p["confidence"],
                            "track_id": tid,
                            "person_id": person_id,
                            "person_name": person_name,
                            "is_known_person": is_known,
                            "description": f"Human presence detected during restricted schedule ({after_start} - {after_end}).",
                        }
                    )

            # Restricted zone checks
            if enable_zones:
                for zone in zones:
                    if not zone.get("is_active", True):
                        continue
                    pts = zone.get("polygon_points") or []
                    inside = point_in_polygon(foot_x, foot_y, pts) or point_in_polygon(foot_x, center_y, pts)
                    zid = zone["id"]

                    if inside:
                        triggered_zones.append(zid)
                        if track:
                            if zid not in track.currently_in_zones:
                                track.currently_in_zones.add(zid)
                                track.zone_entry_times[zid] = ts
                                hist = track.zone_exit_history.setdefault(zid, deque(maxlen=10))
                                hist.append(ts)
                                # Repeated entry attempts (>=3 entries in 90s)
                                recent_entries = [t for t in hist if (ts - t) <= 90.0]
                                if len(recent_entries) >= 3:
                                    events.append(
                                        {
                                            "event_type": "REPEATED_ENTRY_ATTEMPT",
                                            "category": "intrusion",
                                            "severity": "HIGH",
                                            "label": f"Repeated Entry Attempts ({zone['name']})",
                                            "confidence": p["confidence"],
                                            "track_id": tid,
                                            "zone_name": zone["name"],
                                            "person_id": person_id,
                                            "person_name": person_name,
                                            "is_known_person": is_known,
                                            "description": f"Track #{tid} entered {zone['name']} {len(recent_entries)} times within 90s.",
                                        }
                                    )

                            dwell_in_zone = ts - track.zone_entry_times.get(zid, ts)
                            if dwell_in_zone >= loiter_limit:
                                events.append(
                                    {
                                        "event_type": "LOITERING",
                                        "category": "activity",
                                        "severity": "MEDIUM",
                                        "label": f"Loitering Detected ({zone['name']})",
                                        "confidence": p["confidence"],
                                        "track_id": tid,
                                        "zone_name": zone["name"],
                                        "person_id": person_id,
                                        "person_name": person_name,
                                        "is_known_person": is_known,
                                        "description": f"Subject remained inside {zone['name']} for {dwell_in_zone:.1f}s (limit {loiter_limit}s).",
                                    }
                                )

                        # Check if zone intrusion should fire for this person
                        unknown_only = zone.get("trigger_for_unknown_only", True)
                        should_trigger = (not is_known) if unknown_only else (not zone_exempt)
                        if should_trigger:
                            events.append(
                                {
                                    "event_type": "INTRUSION",
                                    "category": "intrusion",
                                    "severity": "HIGH",
                                    "label": f"Restricted Zone Intrusion: {zone['name']}",
                                    "confidence": p["confidence"],
                                    "track_id": tid,
                                    "zone_name": zone["name"],
                                    "person_id": person_id,
                                    "person_name": person_name or "Unknown Person",
                                    "is_known_person": is_known,
                                    "description": f"{'Known (non-exempt)' if is_known else 'Unknown'} person entered restricted zone '{zone['name']}'.",
                                }
                            )
                    else:
                        if track and zid in track.currently_in_zones:
                            track.currently_in_zones.discard(zid)

        return events, list(set(triggered_zones))
