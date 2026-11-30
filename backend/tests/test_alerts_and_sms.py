"""Tests for incident creation, alert deduplication, evidence capture, and SMS logs."""

import numpy as np
from app.database.base import SessionLocal
from app.services.alert_service import record_detection_event
from app.services.sms_service import send_sms


def test_alert_creation_deduplication_and_sms_dispatch(client, auth_headers):
    db = SessionLocal()
    try:
        frame = np.zeros((240, 320, 3), dtype=np.uint8)
        ev1 = record_detection_event(
            db=db,
            camera_id=1,
            event_data={
                "event_type": "WEAPON_DETECTED",
                "category": "weapon",
                "severity": "CRITICAL",
                "label": "Weapon Detected: Gun",
                "confidence": 0.89,
                "description": "Unit test critical weapon detection.",
            },
            frame_bgr=frame,
        )
        assert ev1 is not None
        assert ev1.severity == "CRITICAL"

        # Immediate duplicate should be suppressed by cooldown
        ev_dup = record_detection_event(
            db=db,
            camera_id=1,
            event_data={
                "event_type": "WEAPON_DETECTED",
                "category": "weapon",
                "severity": "CRITICAL",
                "label": "Weapon Detected: Gun",
                "confidence": 0.90,
                "description": "Duplicate check.",
            },
            frame_bgr=frame,
        )
        assert ev_dup is None
    finally:
        db.close()

    # Verify events, evidence, and SMS logs via REST API
    events_res = client.get("/api/events", headers=auth_headers)
    assert events_res.status_code == 200
    assert any(e["event_type"] == "WEAPON_DETECTED" for e in events_res.json())

    sms_res = client.get("/api/settings/sms-logs", headers=auth_headers)
    assert sms_res.status_code == 200
    assert len(sms_res.json()["logs"]) >= 1

    # Test dashboard metrics reflect DB event
    dash_res = client.get("/api/analytics/dashboard?period=today", headers=auth_headers)
    assert dash_res.status_code == 200
    assert dash_res.json()["weapon_alerts"] >= 1


def test_sms_cooldown_behavior():
    db = SessionLocal()
    try:
        l1 = send_sms(db, "+919876500000", "First alert", category="intrusion")
        l2 = send_sms(db, "+919876500000", "Second alert", category="intrusion")
        assert l1.status in ("MOCK_SENT", "SENT")
        assert l2.status == "COOLDOWN_SKIPPED"
    finally:
        db.close()
