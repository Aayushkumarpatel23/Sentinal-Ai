"""Security Alert, Evidence Capture, Deduplication, and Real-Time Notification Service."""

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Dict, Optional
import uuid
import cv2
import numpy as np
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.logging_config import logger
from app.models.entities import (
    ActivityLog,
    DetectionEvent,
    DetectionSettings,
    EvidenceImage,
    RegisteredPerson,
    SecurityAlert,
)
from app.services.sms_service import dispatch_security_sms_to_contacts

# In-memory deduplication cache: (camera_id, event_type, label) -> last_created_utc
_event_cooldown_cache: Dict[tuple, datetime] = {}


def save_evidence_frame(
    frame_bgr: np.ndarray,
    prefix: str = "evidence",
) -> tuple[str, str]:
    """Save an annotated or raw frame to storage/evidence and return (relative_url_path, filename)."""
    settings = get_settings()
    ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
    filename = f"{prefix}_{ts}.jpg"
    full_path = Path(settings.EVIDENCE_DIR) / filename
    cv2.imwrite(str(full_path), frame_bgr, [int(cv2.IMWRITE_JPEG_QUALITY), 92])
    return f"/media/evidence/{filename}", filename


def _build_sms_text(event_type: str, label: str, zone_name: Optional[str], dt: datetime) -> tuple[str, str]:
    time_str = dt.strftime("%I:%M %p")
    if event_type == "WEAPON_DETECTED":
        return (
            "weapon",
            f"CRITICAL SENTINEL AI ALERT: A possible weapon ({label}) was detected at {time_str}. Please verify the live camera feed immediately.",
        )
    if event_type in ("INTRUSION", "REPEATED_ENTRY_ATTEMPT"):
        zone_txt = f" in {zone_name}" if zone_name else " in a restricted area"
        return (
            "intrusion",
            f"SENTINEL AI ALERT: An unknown person was detected{zone_txt} at {time_str}. Check your security dashboard.",
        )
    if event_type in ("AFTER_HOURS", "KNOWN_ALERT_EXCEPTION"):
        return (
            "unauthorized",
            f"SENTINEL AI ALERT: Unauthorized access ({label}) detected at {time_str}. Review your dashboard immediately.",
        )
    return (
        "activity",
        f"SENTINEL AI ALERT: Possible suspicious activity ({label}) detected at {time_str}. Review the captured evidence in your dashboard.",
    )


def record_detection_event(
    db: Session,
    camera_id: Optional[int],
    event_data: Dict[str, Any],
    frame_bgr: Optional[np.ndarray] = None,
    emit_callback: Optional[Callable[[str, dict], None]] = None,
    force: bool = False,
) -> Optional[DetectionEvent]:
    """
    Deduplicates, persists DetectionEvent, captures EvidenceImage, creates SecurityAlert,
    dispatches SMS when configured, and broadcasts over Socket.IO.
    """
    now = datetime.now(timezone.utc)
    det_settings = db.query(DetectionSettings).first()
    cooldown_secs = det_settings.alert_cooldown_seconds if det_settings else 20

    event_type = event_data["event_type"]
    label = event_data["label"]
    dedup_key = (camera_id, event_type, label, event_data.get("person_id"))

    if not force:
        last_seen = _event_cooldown_cache.get(dedup_key)
        if last_seen and (now - last_seen) < timedelta(seconds=cooldown_secs):
            return None

    _event_cooldown_cache[dedup_key] = now

    # Update known person detection stats if applicable
    if event_data.get("person_id"):
        person = db.query(RegisteredPerson).filter(RegisteredPerson.id == event_data["person_id"]).first()
        if person:
            person.last_detected_at = now
            person.detection_count = (person.detection_count or 0) + 1

    event_uid = f"EVT-{now.strftime('%y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
    event = DetectionEvent(
        event_uid=event_uid,
        camera_id=camera_id,
        event_type=event_type,
        category=event_data.get("category", "activity"),
        severity=event_data.get("severity", "MEDIUM"),
        label=label,
        confidence=float(event_data.get("confidence", 0.0)),
        person_id=event_data.get("person_id"),
        person_name=event_data.get("person_name"),
        is_known_person=bool(event_data.get("is_known_person", False)),
        track_id=event_data.get("track_id"),
        zone_name=event_data.get("zone_name"),
        description=event_data.get("description", label),
        metadata_json=event_data.get("metadata_json"),
        status="OPEN",
        created_at=now,
    )
    db.add(event)
    db.flush()

    evidence_url = None
    if frame_bgr is not None:
        evidence_url, fname = save_evidence_frame(frame_bgr, prefix=event_type.lower())
        ev_img = EvidenceImage(
            event_id=event.id,
            camera_id=camera_id,
            file_path=evidence_url,
            file_name=fname,
            capture_type=event_data.get("category", "auto_incident"),
            label=label,
            confidence=float(event_data.get("confidence", 0.0)),
            is_protected=bool(det_settings and det_settings.restrict_sensitive_evidence),
        )
        db.add(ev_img)

    # Create SecurityAlert & dispatch SMS for MEDIUM/HIGH/CRITICAL threat events (not routine KNOWN_PERSON log)
    alert_obj = None
    sms_sent = 0
    is_alertable = event_type not in ("KNOWN_PERSON", "OBJECT_DETECTED")
    if is_alertable:
        sms_cat, sms_body = _build_sms_text(event_type, label, event.zone_name, datetime.now())
        if event.severity in ("MEDIUM", "HIGH", "CRITICAL"):
            sms_sent = dispatch_security_sms_to_contacts(
                db=db,
                category=sms_cat,
                message_body=sms_body,
                event_id=event.id,
            )

        alert_obj = SecurityAlert(
            event_id=event.id,
            title=f"{event.severity}: {label}",
            message=event.description,
            severity=event.severity,
            is_acknowledged=False,
            sms_dispatched=(sms_sent > 0),
        )
        db.add(alert_obj)

        db.add(
            ActivityLog(
                action=f"ALERT_{event_type}",
                actor="AI_PIPELINE",
                details=f"{event.event_uid}: {event.description} (SMS sent: {sms_sent})",
                severity=event.severity,
            )
        )

    db.commit()
    db.refresh(event)

    if is_alertable and emit_callback:
        payload = {
            "id": alert_obj.id if alert_obj else event.id,
            "event_id": event.id,
            "event_uid": event.event_uid,
            "camera_id": camera_id,
            "event_type": event.event_type,
            "category": event.category,
            "severity": event.severity,
            "label": event.label,
            "confidence": event.confidence,
            "zone_name": event.zone_name,
            "description": event.description,
            "evidence_url": evidence_url,
            "sms_dispatched": sms_sent > 0,
            "created_at": event.created_at.isoformat(),
        }
        try:
            emit_callback("security_alert", payload)
        except Exception as exc:
            logger.debug("Emit security_alert failed: %s", exc)

    return event
