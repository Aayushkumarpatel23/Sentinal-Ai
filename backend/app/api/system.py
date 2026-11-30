"""System Health Monitoring & Activity Logs API."""

import psutil
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.ai.model_manager import model_manager
from app.camera.stream_manager import stream_manager
from app.core.config import get_settings
from app.core.security import get_current_user
from app.database.base import get_db
from app.models.entities import ActivityLog, Camera, User

router = APIRouter(prefix="/api/system", tags=["System Health"])


@router.get("/health")
def system_health(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    settings = get_settings()
    vm = psutil.virtual_memory()
    cpu_pct = psutil.cpu_percent(interval=0.1)

    cameras = db.query(Camera).all()
    cam_states = []
    for c in cameras:
        w = stream_manager.get_worker(c.id)
        cam_states.append(
            {
                "id": c.id,
                "name": c.name,
                "status": w.status if w else c.status,
                "fps": w.fps if w else 0.0,
                "inference_ms": w.inference_ms if w else 0.0,
            }
        )

    return {
        "status": "OPERATIONAL",
        "environment": settings.ENVIRONMENT,
        "cpu_percent": round(cpu_pct, 1),
        "ram_percent": round(vm.percent, 1),
        "ram_used_gb": round(vm.used / (1024**3), 2),
        "ram_total_gb": round(vm.total / (1024**3), 2),
        "ai_engine": model_manager.get_health(),
        "cameras": cam_states,
        "sms_gateway": "twilio" if settings.twilio_configured else ("mock_dev" if settings.MOCK_OTP_MODE else "unconfigured"),
    }


@router.get("/public-ping")
def public_ping():
    return {"status": "ONLINE", "service": "SENTINEL AI Backend"}


@router.get("/activity-logs")
def get_activity_logs(limit: int = 60, db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    logs = db.query(ActivityLog).order_by(ActivityLog.created_at.desc()).limit(limit).all()
    return [
        {
            "id": l.id,
            "action": l.action,
            "actor": l.actor,
            "details": l.details,
            "severity": l.severity,
            "created_at": l.created_at.isoformat(),
        }
        for l in logs
    ]
