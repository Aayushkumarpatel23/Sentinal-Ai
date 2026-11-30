"""Temporal object tracking state manager (dwell time, speed, zone crossings)."""

from collections import deque
from dataclasses import dataclass, field
import math
import time
from typing import Deque, Dict, List, Optional, Tuple


@dataclass
class TrackState:
    track_id: int
    label: str
    first_seen: float
    last_seen: float
    centroids: Deque[Tuple[float, float, float]] = field(default_factory=lambda: deque(maxlen=30))  # (x_norm, y_norm, ts)
    zone_entry_times: Dict[int, float] = field(default_factory=dict)  # zone_id -> first entry ts
    zone_exit_history: Dict[int, Deque[float]] = field(default_factory=dict)  # zone_id -> entry timestamps
    currently_in_zones: set = field(default_factory=set)
    speed_norm_per_sec: float = 0.0
    dwell_seconds: float = 0.0


class ObjectTrackManager:
    """Maintains per-camera track histories for ByteTrack IDs."""

    def __init__(self, stale_timeout: float = 10.0):
        self.stale_timeout = stale_timeout
        self.tracks: Dict[int, TrackState] = {}

    def update(self, detections: List[Dict], now: Optional[float] = None) -> Dict[int, TrackState]:
        ts = now or time.time()
        active_ids = set()

        for det in detections:
            tid = det.get("track_id")
            if tid is None:
                continue
            active_ids.add(tid)
            x1, y1, x2, y2 = det["bbox_norm"]
            cx = (x1 + x2) / 2.0
            cy = (y1 + y2) / 2.0

            state = self.tracks.get(tid)
            if state is None:
                state = TrackState(track_id=tid, label=det["label"], first_seen=ts, last_seen=ts)
                self.tracks[tid] = state

            state.last_seen = ts
            state.dwell_seconds = ts - state.first_seen
            if state.centroids:
                prev_x, prev_y, prev_ts = state.centroids[-1]
                dt = max(ts - prev_ts, 0.01)
                dist = math.hypot(cx - prev_x, cy - prev_y)
                # Instantaneous normalized speed (fraction of frame per second * 100 for intuitive threshold)
                state.speed_norm_per_sec = (dist / dt) * 100.0
            state.centroids.append((cx, cy, ts))

        # Prune stale tracks
        stale = [tid for tid, st in self.tracks.items() if (ts - st.last_seen) > self.stale_timeout]
        for tid in stale:
            del self.tracks[tid]

        return self.tracks
