"""Tests for camera API, OpenCV frame encoding, and real AI model inference."""

import cv2
import numpy as np
from app.ai.model_manager import model_manager
from app.ai.object_tracking import ObjectTrackManager


def test_list_and_create_camera(client, auth_headers):
    res = client.get("/api/cameras", headers=auth_headers)
    assert res.status_code == 200
    cams = res.json()
    assert len(cams) >= 1

    create_res = client.post(
        "/api/cameras",
        headers=auth_headers,
        json={
            "name": "CAM-TEST-USB",
            "camera_type": "usb",
            "source": "1",
            "location": "Lab Bay",
            "resolution_width": 640,
            "resolution_height": 480,
            "target_fps": 20,
        },
    )
    assert create_res.status_code == 201
    cam_id = create_res.json()["id"]

    del_res = client.delete(f"/api/cameras/{cam_id}", headers=auth_headers)
    assert del_res.status_code == 200


def test_real_yolo_and_weapon_inference_on_image(client, auth_headers):
    # Create a clean synthetic BGR test image and verify real YOLO & Weapon pipelines execute without error
    img = np.zeros((480, 640, 3), dtype=np.uint8)
    cv2.rectangle(img, (200, 150), (350, 400), (200, 200, 200), -1)
    ok, buf = cv2.imencode(".jpg", img)
    assert ok

    res = client.post(
        "/api/events/ai/analyze-image",
        headers=auth_headers,
        files={"file": ("test.jpg", buf.tobytes(), "image/jpeg")},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["width"] == 640
    assert body["height"] == 480
    assert isinstance(body["objects"], list)
    assert isinstance(body["weapons"], list)
    assert isinstance(body["faces"], list)


def test_object_track_manager_speed_and_dwell():
    tm = ObjectTrackManager()
    tm.update([{"track_id": 7, "label": "person", "bbox_norm": [0.1, 0.1, 0.2, 0.3]}], now=100.0)
    tracks = tm.update([{"track_id": 7, "label": "person", "bbox_norm": [0.4, 0.1, 0.5, 0.3]}], now=101.0)
    assert 7 in tracks
    assert tracks[7].dwell_seconds == 1.0
    assert tracks[7].speed_norm_per_sec > 25.0


def test_models_loaded_metadata():
    health = model_manager.get_health()
    assert "models" in health
    assert "weapon_detector" in health["models"]
