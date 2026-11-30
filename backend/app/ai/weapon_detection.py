"""Dedicated YOLOv8 Weapon Detection Engine (Subh775/Threat-Detection-YOLOv8n)."""

from typing import Any, Dict, List
import numpy as np
from ultralytics import YOLO

from app.core.logging_config import logger


class WeaponDetector:
    """
    Runs inference using dedicated threat/weapon weights (`weapon_yolov8n.pt`).
    Documented classes: {0: 'Gun', 1: 'explosion', 2: 'grenade', 3: 'knife'}
    """

    def __init__(self, weights_path: str, device: str = "cpu"):
        self.weights_path = weights_path
        self.device = device
        self.model = YOLO(weights_path)
        self.names = self.model.names
        logger.info("Loaded Dedicated Weapon Detector from %s | Classes: %s", weights_path, self.names)

    def detect(self, frame: np.ndarray, conf: float = 0.55) -> List[Dict[str, Any]]:
        h, w = frame.shape[:2]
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

        xyxy = r.boxes.xyxy.cpu().numpy()
        confs = r.boxes.conf.cpu().numpy()
        clss = r.boxes.cls.cpu().numpy().astype(int)

        for box, score, cls_id in zip(xyxy, confs, clss):
            x1, y1, x2, y2 = [float(v) for v in box]
            label = str(self.names.get(int(cls_id), f"weapon_{cls_id}"))
            detections.append(
                {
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
