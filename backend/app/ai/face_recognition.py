"""InsightFace Face Detection & Embedding Recognition Engine."""

import threading
from typing import Any, Dict, List, Optional, Tuple
import numpy as np
from insightface.app import FaceAnalysis

from app.core.logging_config import logger


class FaceRecognizer:
    def __init__(self, root: str, pack: str = "buffalo_sc", use_gpu: bool = False):
        providers = ["CUDAExecutionProvider", "CPUExecutionProvider"] if use_gpu else ["CPUExecutionProvider"]
        self.app = FaceAnalysis(name=pack, root=root, providers=providers)
        self.app.prepare(ctx_id=0 if use_gpu else -1, det_size=(640, 640))
        self.lock = threading.Lock()
        self.known_gallery: List[Dict[str, Any]] = []
        logger.info("Loaded InsightFace pack=%s from %s", pack, root)

    def refresh_gallery(self, gallery_records: List[Dict[str, Any]]):
        """
        gallery_records: list of dicts {
            'person_id': int, 'name': str, 'category': str,
            'alert_on_sight': bool, 'restricted_zone_exempt': bool,
            'embedding': np.ndarray (512-d normalized float32)
        }
        """
        with self.lock:
            self.known_gallery = gallery_records
        logger.info("Refreshed face recognition gallery: %d embeddings loaded", len(gallery_records))

    def extract_embedding(self, image_bgr: np.ndarray) -> Tuple[Optional[np.ndarray], float, Optional[List[int]]]:
        """Extract the primary face embedding from an uploaded or captured photo."""
        faces = self.app.get(image_bgr)
        if not faces:
            return None, 0.0, None
        # Choose largest / highest score face
        best_face = max(
            faces,
            key=lambda f: (f.bbox[2] - f.bbox[0]) * (f.bbox[3] - f.bbox[1]) * float(f.det_score),
        )
        emb = best_face.normed_embedding.astype(np.float32)
        bbox = [int(v) for v in best_face.bbox]
        return emb, float(best_face.det_score), bbox

    def recognize_faces(self, frame_bgr: np.ndarray, similarity_threshold: float = 0.45) -> List[Dict[str, Any]]:
        """Detect all faces in a frame and match each against the known gallery."""
        h, w = frame_bgr.shape[:2]
        faces = self.app.get(frame_bgr)
        if not faces:
            return []

        with self.lock:
            gallery = list(self.known_gallery)

        results: List[Dict[str, Any]] = []
        for face in faces:
            emb = face.normed_embedding.astype(np.float32)
            x1, y1, x2, y2 = [int(v) for v in face.bbox]
            best_match = None
            best_sim = -1.0

            for entry in gallery:
                sim = float(np.dot(emb, entry["embedding"]))
                if sim > best_sim:
                    best_sim = sim
                    best_match = entry

            is_known = best_match is not None and best_sim >= similarity_threshold
            results.append(
                {
                    "status": "KNOWN" if is_known else "UNKNOWN",
                    "person_id": best_match["person_id"] if is_known else None,
                    "name": best_match["name"] if is_known else "Unknown Individual",
                    "category": best_match["category"] if is_known else "Unregistered",
                    "alert_on_sight": best_match["alert_on_sight"] if is_known else False,
                    "restricted_zone_exempt": best_match["restricted_zone_exempt"] if is_known else False,
                    "similarity": round(max(0.0, best_sim), 4) if best_match else 0.0,
                    "det_score": round(float(face.det_score), 4),
                    "bbox_px": [max(0, x1), max(0, y1), min(w, x2), min(h, y2)],
                    "bbox_norm": [
                        round(max(0.0, x1 / w), 4),
                        round(max(0.0, y1 / h), 4),
                        round(min(1.0, x2 / w), 4),
                        round(min(1.0, y2 / h), 4),
                    ],
                }
            )
        return results
