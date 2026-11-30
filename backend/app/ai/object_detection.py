"""YOLOv8 COCO Object Detection & ByteTrack Tracking integration."""

from typing import Any, Dict, List
import numpy as np
from ultralytics import YOLO

from app.core.logging_config import logger


class ObjectDetector:
    def __init__(self, weights_path: str, device: str = "cpu"):
        self.weights_path = weights_path
        self.device = device
        self.model = YOLO(weights_path)
        self.names = self.model.names
        logger.info("Loaded YOLOv8 Object Detector from %s (%d classes)", weights_path, len(self.names))

    def detect_and_track(
        self,
        frame: np.ndarray,
        conf: float = 0.45,
        use_tracking: bool = True,
    ) -> List[Dict[str, Any]]:
        """Run YOLOv8 detection (with optional ByteTrack persistence) on a BGR frame."""
        h, w = frame.shape[:2]
        if use_tracking:
            results = self.model.track(
                source=frame,
                conf=conf,
                persist=True,
                tracker="bytetrack.yaml",
                device=self.device,
                verbose=False,
            )
        else:
            results = self.model.predict(
                source=frame,
                conf=conf,
                device=self.device,
                verbose=False,
            )

        detections: List[Dict[str, Any]] = []
        if not results:
            return detections

        r = results[0]
        if r.boxes is None or len(r.boxes) == 0:
            return detections

        boxes = r.boxes
        xyxy = boxes.xyxy.cpu().numpy()
        confs = boxes.conf.cpu().numpy()
        clss = boxes.cls.cpu().numpy().astype(int)
        ids = boxes.id.cpu().numpy().astype(int) if boxes.id is not None else [None] * len(xyxy)

        for idx, (box, score, cls_id, track_id) in enumerate(zip(xyxy, confs, clss, ids)):
            x1, y1, x2, y2 = [float(v) for v in box]
            label = str(self.names.get(int(cls_id), f"class_{cls_id}"))
            detections.append(
                {
                    "track_id": int(track_id) if track_id is not None else None,
                    "class_id": int(cls_id),
                    "label": label,
                    "confidence": round(float(score), 4),
                    "bbox_px": [int(x1), int(y1), int(x2), int(y2)],
                    "bbox_norm": [
                        round(max(0.0, x1 / w), 4),
                        round(max(0.0, y1 / h), 4),
                        round(min(1.0, x2 / w), 4),
                        round(min(1.0, y2 / h), 4),
                    ],
                }
            )
        return detections
