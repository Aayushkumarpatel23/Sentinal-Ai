"""Tests for restricted zone ray-casting, spatial intrusion, and incident export."""

from app.ai.activity_detection import ActivityDetector, point_in_polygon
from app.ai.object_tracking import ObjectTrackManager


def test_point_in_polygon_raycasting():
    square = [
        {"x": 0.2, "y": 0.2},
        {"x": 0.6, "y": 0.2},
        {"x": 0.6, "y": 0.8},
        {"x": 0.2, "y": 0.8},
    ]
    assert point_in_polygon(0.4, 0.5, square) is True
    assert point_in_polygon(0.1, 0.1, square) is False


def test_restricted_zone_triggers_for_unknown_not_exempt_known():
    detector = ActivityDetector()
    tm = ObjectTrackManager()
    zones = [
        {
            "id": 1,
            "name": "Vault Perimeter",
            "polygon_points": [
                {"x": 0.2, "y": 0.2},
                {"x": 0.8, "y": 0.2},
                {"x": 0.8, "y": 0.9},
                {"x": 0.2, "y": 0.9},
            ],
            "is_active": True,
            "trigger_for_unknown_only": True,
        }
    ]
    settings_dict = {
        "crowd_count_threshold": 5,
        "motion_spike_threshold": 100.0,
        "loitering_seconds": 10.0,
        "enable_restricted_zones": True,
        "monitoring_schedule_enabled": False,
    }
    person_det = [{"track_id": 12, "label": "person", "confidence": 0.91, "bbox_norm": [0.3, 0.3, 0.5, 0.8]}]
    tracks = tm.update(person_det, now=1000.0)

    # Case 1: Unknown person enters zone -> INTRUSION triggered
    events_unknown, trig = detector.analyze_spatial_and_temporal(
        detections=person_det,
        tracks=tracks,
        faces=[],
        zones=zones,
        settings_dict=settings_dict,
        now=1000.0,
    )
    assert 1 in trig
    assert any(e["event_type"] == "INTRUSION" for e in events_unknown)

    # Case 2: Known person (exempt) in same zone -> NO intrusion triggered
    known_faces = [
        {
            "status": "KNOWN",
            "person_id": 42,
            "name": "Authorized Staff",
            "restricted_zone_exempt": True,
            "bbox_norm": [0.35, 0.32, 0.45, 0.45],
        }
    ]
    events_known, _ = detector.analyze_spatial_and_temporal(
        detections=person_det,
        tracks=tracks,
        faces=known_faces,
        zones=zones,
        settings_dict=settings_dict,
        now=1001.0,
    )
    assert not any(e["event_type"] == "INTRUSION" for e in events_known)


def test_events_export_endpoints(client, auth_headers):
    csv_res = client.get("/api/events/export/csv", headers=auth_headers)
    assert csv_res.status_code == 200
    assert "Event UID" in csv_res.text

    pdf_res = client.get("/api/events/export/pdf", headers=auth_headers)
    assert pdf_res.status_code == 200
    assert pdf_res.content[:4] == b"%PDF"
