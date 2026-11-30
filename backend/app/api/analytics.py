"""Dashboard Analytics, Activity Timeline, and Daily/Weekly Security Reports (DB-backed)."""

from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.camera.stream_manager import stream_manager
from app.core.security import get_current_user
from app.database.base import get_db
from app.models.entities import (
    ActivityLog,
    Camera,
    DetectionEvent,
    RegisteredPerson,
    SecurityAlert,
    User,
)

router = APIRouter(prefix="/api/analytics", tags=["Analytics & Reports"])


def _resolve_date_range(period: str, start_date: Optional[str], end_date: Optional[str]):
    now = datetime.now(timezone.utc)
    if period == "today":
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        end = now
    elif period == "7d":
        start = now - timedelta(days=7)
        end = now
    elif period == "30d":
        start = now - timedelta(days=30)
        end = now
    elif period == "custom" and start_date:
        try:
            start = datetime.fromisoformat(start_date.replace("Z", "+00:00"))
        except ValueError:
            start = now - timedelta(days=7)
        if end_date:
            try:
                end = datetime.fromisoformat(end_date.replace("Z", "+00:00"))
            except ValueError:
                end = now
        else:
            end = now
    else:
        start = now - timedelta(days=7)
        end = now
    return start, end


@router.get("/dashboard")
def get_dashboard_metrics(
    period: str = "today",  # today | 7d | 30d | custom
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    start_dt, end_dt = _resolve_date_range(period, start_date, end_date)
    today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)

    cameras = db.query(Camera).all()
    total_cameras = len(cameras)
    active_cameras = sum(1 for c in cameras if (stream_manager.get_worker(c.id) and stream_manager.get_worker(c.id).running) or c.is_active)

    events = (
        db.query(DetectionEvent)
        .filter(DetectionEvent.created_at >= start_dt, DetectionEvent.created_at <= end_dt)
        .order_by(DetectionEvent.created_at.desc())
        .all()
    )

    today_incidents = (
        db.query(func.count(DetectionEvent.id))
        .filter(DetectionEvent.created_at >= today_start, DetectionEvent.event_type != "KNOWN_PERSON")
        .scalar()
        or 0
    )

    known_detected = sum(1 for e in events if e.is_known_person or e.event_type == "KNOWN_PERSON")
    unknown_detected = sum(1 for e in events if (not e.is_known_person) and e.event_type in ("INTRUSION", "UNKNOWN_PERSON", "REPEATED_ENTRY_ATTEMPT"))
    intrusion_alerts = sum(1 for e in events if e.event_type in ("INTRUSION", "REPEATED_ENTRY_ATTEMPT"))
    weapon_alerts = sum(1 for e in events if e.event_type == "WEAPON_DETECTED")
    suspicious_alerts = sum(
        1
        for e in events
        if e.event_type in ("SUSPICIOUS_ACTIVITY", "FIGHTING", "FALL_DETECTED", "LOITERING", "CROWD_ANOMALY", "AFTER_HOURS")
    )
    unacknowledged_alerts = db.query(func.count(SecurityAlert.id)).filter(SecurityAlert.is_acknowledged == False).scalar() or 0
    registered_persons_count = db.query(func.count(RegisteredPerson.id)).scalar() or 0

    # Time-series chart data
    bucket_format = "%H:00" if period == "today" else "%b %d"
    series_map = defaultdict(lambda: {"bucket": "", "intrusions": 0, "weapons": 0, "activity": 0, "known": 0})
    for ev in reversed(events):
        if not ev.created_at:
            continue
        key = ev.created_at.strftime(bucket_format)
        series_map[key]["bucket"] = key
        if ev.event_type in ("INTRUSION", "REPEATED_ENTRY_ATTEMPT"):
            series_map[key]["intrusions"] += 1
        elif ev.event_type == "WEAPON_DETECTED":
            series_map[key]["weapons"] += 1
        elif ev.event_type == "KNOWN_PERSON":
            series_map[key]["known"] += 1
        else:
            series_map[key]["activity"] += 1

    # Severity breakdown
    severity_counts = {"LOW": 0, "MEDIUM": 0, "HIGH": 0, "CRITICAL": 0}
    for ev in events:
        if ev.severity in severity_counts:
            severity_counts[ev.severity] += 1

    recent_events = [
        {
            "id": e.id,
            "event_uid": e.event_uid,
            "event_type": e.event_type,
            "severity": e.severity,
            "label": e.label,
            "confidence": e.confidence,
            "person_name": e.person_name,
            "zone_name": e.zone_name,
            "status": e.status,
            "evidence_url": e.evidence_images[0].file_path if e.evidence_images else None,
            "created_at": e.created_at.isoformat(),
        }
        for e in events[:12]
    ]

    return {
        "period": period,
        "total_cameras": total_cameras,
        "active_cameras": active_cameras,
        "registered_persons": registered_persons_count,
        "known_persons_detected": known_detected,
        "unknown_persons_detected": unknown_detected,
        "intrusion_alerts": intrusion_alerts,
        "weapon_alerts": weapon_alerts,
        "suspicious_activity_alerts": suspicious_alerts,
        "total_incidents_today": today_incidents,
        "unacknowledged_alerts": unacknowledged_alerts,
        "severity_breakdown": [{"name": k, "value": v} for k, v in severity_counts.items()],
        "timeline_series": list(series_map.values()),
        "recent_events": recent_events,
    }


@router.get("/timeline")
def get_security_timeline(limit: int = 50, db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    events = db.query(DetectionEvent).order_by(DetectionEvent.created_at.desc()).limit(limit).all()
    logs = db.query(ActivityLog).order_by(ActivityLog.created_at.desc()).limit(limit).all()

    items = []
    for e in events:
        items.append(
            {
                "kind": "detection",
                "id": f"evt-{e.id}",
                "title": e.label,
                "subtitle": e.description,
                "severity": e.severity,
                "event_type": e.event_type,
                "evidence_url": e.evidence_images[0].file_path if e.evidence_images else None,
                "timestamp": e.created_at.isoformat(),
            }
        )
    for l in logs:
        items.append(
            {
                "kind": "system",
                "id": f"log-{l.id}",
                "title": l.action.replace("_", " ").title(),
                "subtitle": l.details,
                "severity": l.severity,
                "actor": l.actor,
                "timestamp": l.created_at.isoformat(),
            }
        )

    items.sort(key=lambda x: x["timestamp"], reverse=True)
    return items[:limit]


@router.get("/reports/summary")
def get_security_summary_report(
    window: str = "daily",  # daily | weekly
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    now = datetime.now(timezone.utc)
    days = 1 if window == "daily" else 7
    since = now - timedelta(days=days)

    events = db.query(DetectionEvent).filter(DetectionEvent.created_at >= since).all()
    by_type = defaultdict(int)
    by_severity = defaultdict(int)
    resolved_count = 0
    for e in events:
        by_type[e.event_type] += 1
        by_severity[e.severity] += 1
        if e.status == "RESOLVED":
            resolved_count += 1

    return {
        "window": window,
        "generated_at": now.isoformat(),
        "period_start": since.isoformat(),
        "period_end": now.isoformat(),
        "total_events": len(events),
        "resolved_events": resolved_count,
        "open_events": len(events) - resolved_count,
        "by_type": [{"type": k, "count": v} for k, v in by_type.items()],
        "by_severity": [{"severity": k, "count": v} for k, v in by_severity.items()],
    }
