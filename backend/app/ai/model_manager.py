"""AI Model Manager: GPU/CPU selection, model lifecycle, and health status."""

import os
import threading
from app.core.config import get_settings
from app.core.logging_config import logger


def _detect_device():
    """Detect CUDA availability lazily, skipping in TESTING mode."""
    if os.environ.get("TESTING", "").lower() in ("1", "true", "yes"):
        return "cpu", False
    import torch
    cuda = torch.cuda.is_available()
    return ("cuda:0" if cuda else "cpu"), cuda


class AIModelManager:
    def __init__(self):
        self.lock = threading.Lock()
        self._device_resolved = False
        self._device = "cpu"
        self._cuda_available = False
        self.status = {
            "object_detector": {"loaded": False, "model": "yolov8n.pt", "device": "cpu", "error": None},
            "pose_estimator": {"loaded": False, "model": "yolov8n-pose.pt", "device": "cpu", "error": None},
            "weapon_detector": {"loaded": False, "model": "weapon_yolov8n.pt", "device": "cpu", "error": None},
            "face_recognizer": {"loaded": False, "model": "insightface:buffalo_sc", "device": "cpu", "error": None},
        }
        self._object_detector = None
        self._pose_estimator = None
        self._weapon_detector = None
        self._face_recognizer = None

    @property
    def device(self):
        if not self._device_resolved:
            self._device, self._cuda_available = _detect_device()
            self._device_resolved = True
            for k in self.status:
                self.status[k]["device"] = self._device
        return self._device

    @property
    def cuda_available(self):
        if not self._device_resolved:
            _ = self.device  # triggers resolution
        return self._cuda_available

    def load_all(self):
        """Preload all AI models safely with fallback logging."""
        settings = get_settings()
        logger.info("Initializing SENTINEL AI inference engines on device=%s", self.device)
        self.get_object_detector(settings.YOLO_OBJECT_MODEL)
        self.get_weapon_detector(settings.YOLO_WEAPON_MODEL)
        self.get_pose_estimator(settings.YOLO_POSE_MODEL)
        self.get_face_recognizer(settings.INSIGHTFACE_ROOT, settings.INSIGHTFACE_PACK)

    def get_object_detector(self, weights_path: str = None):
        if self._object_detector is None:
            with self.lock:
                if self._object_detector is None:
                    from app.ai.object_detection import ObjectDetector

                    settings = get_settings()
                    path = weights_path or settings.YOLO_OBJECT_MODEL
                    try:
                        self._object_detector = ObjectDetector(path, device=self.device)
                        self.status["object_detector"]["loaded"] = True
                        self.status["object_detector"]["classes"] = list(self._object_detector.names.values())[:15]
                    except Exception as exc:
                        self.status["object_detector"]["error"] = str(exc)
                        logger.error("Failed loading ObjectDetector: %s", exc)
        return self._object_detector

    def get_weapon_detector(self, weights_path: str = None):
        if self._weapon_detector is None:
            with self.lock:
                if self._weapon_detector is None:
                    from app.ai.weapon_detection import WeaponDetector

                    settings = get_settings()
                    path = weights_path or settings.YOLO_WEAPON_MODEL
                    try:
                        self._weapon_detector = WeaponDetector(path, device=self.device)
                        self.status["weapon_detector"]["loaded"] = True
                        self.status["weapon_detector"]["classes"] = list(self._weapon_detector.names.values())
                    except Exception as exc:
                        self.status["weapon_detector"]["error"] = str(exc)
                        logger.error("Failed loading WeaponDetector: %s", exc)
        return self._weapon_detector

    def get_pose_estimator(self, weights_path: str = None):
        if self._pose_estimator is None:
            with self.lock:
                if self._pose_estimator is None:
                    from ultralytics import YOLO

                    settings = get_settings()
                    path = weights_path or settings.YOLO_POSE_MODEL
                    try:
                        self._pose_estimator = YOLO(path)
                        self.status["pose_estimator"]["loaded"] = True
                        logger.info("Loaded YOLOv8 Pose Estimator from %s", path)
                    except Exception as exc:
                        self.status["pose_estimator"]["error"] = str(exc)
                        logger.error("Failed loading Pose Estimator: %s", exc)
        return self._pose_estimator

    def get_face_recognizer(self, root: str = None, pack: str = None):
        if self._face_recognizer is None:
            with self.lock:
                if self._face_recognizer is None:
                    from app.ai.face_recognition import FaceRecognizer

                    settings = get_settings()
                    try:
                        self._face_recognizer = FaceRecognizer(
                            root=root or settings.INSIGHTFACE_ROOT,
                            pack=pack or settings.INSIGHTFACE_PACK,
                            use_gpu=self.cuda_available,
                        )
                        self.status["face_recognizer"]["loaded"] = True
                    except Exception as exc:
                        self.status["face_recognizer"]["error"] = str(exc)
                        logger.error("Failed loading FaceRecognizer: %s", exc)
        return self._face_recognizer

    def get_health(self) -> dict:
        return {
            "device": self.device,
            "cuda_available": self.cuda_available,
            "models": self.status,
        }


model_manager = AIModelManager()
