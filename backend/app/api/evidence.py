"""Evidence Gallery API: list, filter, download, and delete authorized evidence records."""

from pathlib import Path
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import get_current_user
from app.database.base import get_db
from app.models.entities import EvidenceImage, User

router = APIRouter(prefix="/api/evidence", tags=["Evidence Gallery"])


@router.get("")
def list_evidence(
    capture_type: Optional[str] = None,
    search: Optional[str] = None,
    limit: int = 100,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    q = db.query(EvidenceImage)
    if capture_type and capture_type != "ALL":
        q = q.filter(EvidenceImage.capture_type == capture_type)
    if search:
        like = f"%{search.strip()}%"
        q = q.filter((EvidenceImage.label.ilike(like)) | (EvidenceImage.file_name.ilike(like)))
    rows = q.order_by(EvidenceImage.created_at.desc()).limit(limit).all()
    return [
        {
            "id": r.id,
            "event_id": r.event_id,
            "event_uid": r.event.event_uid if r.event else None,
            "event_type": r.event.event_type if r.event else None,
            "severity": r.event.severity if r.event else "INFO",
            "camera_id": r.camera_id,
            "file_path": r.file_path,
            "file_name": r.file_name,
            "capture_type": r.capture_type,
            "label": r.label,
            "confidence": r.confidence,
            "is_protected": r.is_protected,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]


@router.get("/{evidence_id}/download")
def download_evidence(evidence_id: int, db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    ev = db.query(EvidenceImage).filter(EvidenceImage.id == evidence_id).first()
    if not ev:
        raise HTTPException(status_code=404, detail="Evidence image not found.")
    full_path = Path(get_settings().EVIDENCE_DIR) / ev.file_name
    if not full_path.exists():
        raise HTTPException(status_code=404, detail="Evidence file missing from storage.")
    return FileResponse(path=str(full_path), filename=ev.file_name, media_type="image/jpeg")


@router.delete("/{evidence_id}")
def delete_evidence(evidence_id: int, db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    ev = db.query(EvidenceImage).filter(EvidenceImage.id == evidence_id).first()
    if not ev:
        raise HTTPException(status_code=404, detail="Evidence image not found.")
    full_path = Path(get_settings().EVIDENCE_DIR) / ev.file_name
    if full_path.exists():
        full_path.unlink(missing_ok=True)
    db.delete(ev)
    db.commit()
    return {"success": True}
