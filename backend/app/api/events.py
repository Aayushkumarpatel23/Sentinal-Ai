"""Security Events, Alerts Center, CSV/PDF Export, and On-Demand AI Image Inference API."""

from datetime import datetime, timezone
from typing import Optional
import cv2
import numpy as np
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.ai.model_manager import model_manager
from app.core.security import get_current_user
from app.database.base import get_db
from app.models.entities import DetectionEvent, DetectionSettings, SecurityAlert, User
from app.schemas.api_schemas import EventStatusUpdate
from app.services.alert_service import record_detection_event
from app.services.report_service import generate_events_csv, generate_events_pdf

router = APIRouter(prefix="/api/events", tags=["Security Events & Alerts"])


def _serialize_event(ev: DetectionEvent) -> dict:
    evidence = ev.evidence_images[0].file_path if ev.evidence_images else None
    return {
        "id": ev.id,
        "event_uid": ev.event_uid,
        "camera_id": ev.camera_id,
        "event_type": ev.event_type,
        "category": ev.category,
        "severity": ev.severity,
        "label": ev.label,
        "confidence": ev.confidence,
        "person_id": ev.person_id,
        "person_name": ev.person_name,
        "is_known_person": ev.is_known_person,
        "track_id": ev.track_id,
        "zone_name": ev.zone_name,
        "description": ev.description,
        "status": ev.status,
        "evidence_url": evidence,
        "created_at": ev.created_at.isoformat() if ev.created_at else None,
        "reviewed_at": ev.reviewed_at.isoformat() if ev.reviewed_at else None,
    }


def _filter_events_query(
    db: Session,
    search: Optional[str] = None,
    severity: Optional[str] = None,
    event_type: Optional[str] = None,
    status_filter: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
):
    q = db.query(DetectionEvent)
    if search:
        like = f"%{search.strip()}%"
        q = q.filter(
            (DetectionEvent.event_type.ilike(like))
            | (DetectionEvent.label.ilike(like))
            | (DetectionEvent.description.ilike(like))
            | (DetectionEvent.event_uid.ilike(like))
        )
    if severity and severity != "ALL":
        q = q.filter(DetectionEvent.severity == severity.upper())
    if event_type and event_type != "ALL":
        q = q.filter(DetectionEvent.event_type == event_type.upper())
    if status_filter and status_filter != "ALL":
        q = q.filter(DetectionEvent.status == status_filter.upper())
    if start_date:
        try:
            dt = datetime.fromisoformat(start_date.replace("Z", "+00:00"))
            q = q.filter(DetectionEvent.created_at >= dt)
        except ValueError:
            pass
    if end_date:
        try:
            dt = datetime.fromisoformat(end_date.replace("Z", "+00:00"))
            q = q.filter(DetectionEvent.created_at <= dt)
        except ValueError:
            pass
    return q.order_by(DetectionEvent.created_at.desc())


@router.get("")
def list_events(
    search: Optional[str] = None,
    severity: Optional[str] = None,
    event_type: Optional[str] = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    limit: int = 100,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    events = _filter_events_query(db, search, severity, event_type, status_filter, start_date, end_date).limit(limit).all()
    return [_serialize_event(e) for e in events]


@router.patch("/{event_id}/status")
def update_event_status(
    event_id: int,
    payload: EventStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ev = db.query(DetectionEvent).filter(DetectionEvent.id == event_id).first()
    if not ev:
        raise HTTPException(status_code=404, detail="Event not found.")
    next_status = payload.status.upper()
    if next_status not in ("OPEN", "REVIEWED", "RESOLVED"):
        raise HTTPException(status_code=400, detail="Invalid status. Use OPEN, REVIEWED, or RESOLVED.")
    ev.status = next_status
    ev.reviewed_by = current_user.id
    ev.reviewed_at = datetime.now(timezone.utc)
    if next_status in ("REVIEWED", "RESOLVED"):
        for alert in ev.alerts:
            alert.is_acknowledged = True
            alert.acknowledged_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(ev)
    return _serialize_event(ev)


@router.delete("/{event_id}")
def delete_event(event_id: int, db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    ev = db.query(DetectionEvent).filter(DetectionEvent.id == event_id).first()
    if not ev:
        raise HTTPException(status_code=404, detail="Event not found.")
    db.delete(ev)
    db.commit()
    return {"success": True}


@router.get("/export/csv")
def export_events_csv(
    severity: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    events = _filter_events_query(db, severity=severity, start_date=start_date, end_date=end_date).limit(1000).all()
    csv_bytes = generate_events_csv(events)
    return Response(
        content=csv_bytes,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="sentinel_ai_incidents.csv"'},
    )


@router.get("/export/pdf")
def export_events_pdf(
    severity: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    events = _filter_events_query(db, severity=severity, start_date=start_date, end_date=end_date).limit(500).all()
    pdf_bytes = generate_events_pdf(events)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="sentinel_ai_report.pdf"'},
    )


# ---------- Alert Center ----------
@router.get("/alerts/recent")
def list_alerts(limit: int = 40, db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    alerts = db.query(SecurityAlert).order_by(SecurityAlert.created_at.desc()).limit(limit).all()
    return [
        {
            "id": a.id,
            "event_id": a.event_id,
            "event_uid": a.event.event_uid if a.event else None,
            "event_type": a.event.event_type if a.event else None,
            "title": a.title,
            "message": a.message,
            "severity": a.severity,
            "is_acknowledged": a.is_acknowledged,
            "sms_dispatched": a.sms_dispatched,
            "evidence_url": a.event.evidence_images[0].file_path if (a.event and a.event.evidence_images) else None,
            "created_at": a.created_at.isoformat(),
        }
        for a in alerts
    ]


@router.post("/alerts/{alert_id}/acknowledge")
def acknowledge_alert(alert_id: int, db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    alert = db.query(SecurityAlert).filter(SecurityAlert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found.")
    alert.is_acknowledged = True
    alert.acknowledged_at = datetime.now(timezone.utc)
    db.commit()
    return {"success": True}


@router.post("/alerts/acknowledge-all")
def acknowledge_all_alerts(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    now = datetime.now(timezone.utc)
    db.query(SecurityAlert).filter(SecurityAlert.is_acknowledged == False).update(
        {"is_acknowledged": True, "acknowledged_at": now}
    )
    db.commit()
    return {"success": True}


# ---------- On-demand AI inference for uploaded test images ----------
@router.post("/ai/analyze-image")
async def analyze_test_image(
    file: UploadFile = File(...),
    log_incidents: bool = False,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """Run real YOLOv8 Object, Weapon, Pose, and InsightFace inference on an uploaded image."""
    raw = await file.read()
    arr = np.frombuffer(raw, dtype=np.uint8)
    frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if frame is None:
        raise HTTPException(status_code=400, detail="Invalid image file.")

    s = db.query(DetectionSettings).first()
    obj_conf = s.object_confidence if s else 0.45
    wp_conf = s.weapon_confidence if s else 0.55
    face_thresh = s.face_similarity_threshold if s else 0.45

    obj_det = model_manager.get_object_detector()
    wp_det = model_manager.get_weapon_detector()
    face_rec = model_manager.get_face_recognizer()

    objects = obj_det.detect_and_track(frame, conf=obj_conf, use_tracking=False) if obj_det else []
    weapons = wp_det.detect(frame, conf=wp_conf) if wp_det else []
    faces = face_rec.recognize_faces(frame, similarity_threshold=face_thresh) if face_rec else []

    if log_incidents:
        for wp in weapons:
            record_detection_event(
                db=db,
                camera_id=None,
                event_data={
                    "event_type": "WEAPON_DETECTED",
                    "category": "weapon",
                    "severity": "CRITICAL",
                    "label": f"Weapon Detected: {wp['label']}",
                    "confidence": wp["confidence"],
                    "description": f"Image inspection detected {wp['label']} ({wp['confidence']*100:.1f}%).",
                },
                frame_bgr=frame,
                force=True,
            )

    return {
        "width": int(frame.shape[1]),
        "height": int(frame.shape[0]),
        "objects": objects,
        "weapons": weapons,
        "faces": faces,
    }
