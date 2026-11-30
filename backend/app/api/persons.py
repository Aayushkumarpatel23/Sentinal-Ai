"""Known Persons Management & InsightFace Embedding Enrollment API."""

from datetime import datetime
from pathlib import Path
from typing import List, Optional
import uuid
import cv2
import numpy as np
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.ai.model_manager import model_manager
from app.camera.stream_manager import stream_manager, sync_face_gallery_from_db
from app.core.config import get_settings
from app.core.security import get_current_user
from app.database.base import get_db
from app.models.entities import ActivityLog, DetectionEvent, FaceEmbedding, RegisteredPerson, User
from app.schemas.api_schemas import PersonUpdate

router = APIRouter(prefix="/api/persons", tags=["Known Persons"])


def _serialize_person(person: RegisteredPerson) -> dict:
    return {
        "id": person.id,
        "name": person.name,
        "category": person.category,
        "description": person.description,
        "alert_on_sight": person.alert_on_sight,
        "restricted_zone_exempt": person.restricted_zone_exempt,
        "last_detected_at": person.last_detected_at.isoformat() if person.last_detected_at else None,
        "detection_count": person.detection_count,
        "created_at": person.created_at.isoformat() if person.created_at else None,
        "photos": [
            {
                "id": emb.id,
                "image_path": emb.image_path,
                "det_score": round(emb.det_score, 3),
                "created_at": emb.created_at.isoformat() if emb.created_at else None,
            }
            for emb in person.embeddings
        ],
    }


def _save_and_enroll_face(db: Session, person: RegisteredPerson, img_bgr: np.ndarray) -> FaceEmbedding:
    face_rec = model_manager.get_face_recognizer()
    if not face_rec:
        raise HTTPException(status_code=503, detail="Face recognition model is unavailable.")

    emb, det_score, _bbox = face_rec.extract_embedding(img_bgr)
    if emb is None:
        raise HTTPException(
            status_code=400,
            detail="No clear human face detected in image. Ensure proper lighting and a front-facing view.",
        )

    settings = get_settings()
    fname = f"person_{person.id}_{uuid.uuid4().hex[:8]}.jpg"
    save_path = Path(settings.KNOWN_PERSONS_DIR) / fname
    cv2.imwrite(str(save_path), img_bgr, [int(cv2.IMWRITE_JPEG_QUALITY), 92])

    emb_row = FaceEmbedding(
        person_id=person.id,
        image_path=f"/media/known_persons/{fname}",
        embedding_bytes=emb.astype(np.float32).tobytes(),
        embedding_dim=int(emb.shape[0]),
        det_score=float(det_score),
    )
    db.add(emb_row)
    return emb_row


@router.get("")
def list_persons(search: Optional[str] = None, db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    q = db.query(RegisteredPerson)
    if search:
        q = q.filter(RegisteredPerson.name.ilike(f"%{search.strip()}%"))
    persons = q.order_by(RegisteredPerson.created_at.desc()).all()
    return [_serialize_person(p) for p in persons]


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_person(
    name: str = Form(...),
    category: str = Form("Authorized"),
    description: Optional[str] = Form(None),
    alert_on_sight: bool = Form(False),
    restricted_zone_exempt: bool = Form(True),
    files: List[UploadFile] = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not files:
        raise HTTPException(status_code=400, detail="At least one face photograph is required.")

    person = RegisteredPerson(
        name=name.strip(),
        category=category.strip(),
        description=description.strip() if description else None,
        alert_on_sight=alert_on_sight,
        restricted_zone_exempt=restricted_zone_exempt,
    )
    db.add(person)
    db.flush()

    enrolled = 0
    for f in files:
        raw = await f.read()
        arr = np.frombuffer(raw, dtype=np.uint8)
        img_bgr = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if img_bgr is None:
            continue
        _save_and_enroll_face(db, person, img_bgr)
        enrolled += 1

    if enrolled == 0:
        db.rollback()
        raise HTTPException(status_code=400, detail="Could not decode or detect a face in the uploaded image(s).")

    db.add(
        ActivityLog(
            user_id=current_user.id,
            action="PERSON_REGISTERED",
            actor=current_user.full_name,
            details=f"Enrolled '{person.name}' ({person.category}) with {enrolled} face embedding(s).",
            severity="INFO",
        )
    )
    db.commit()
    db.refresh(person)
    sync_face_gallery_from_db()
    return _serialize_person(person)


@router.post("/{person_id}/photos")
async def add_person_photos(
    person_id: int,
    files: List[UploadFile] = File(...),
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    person = db.query(RegisteredPerson).filter(RegisteredPerson.id == person_id).first()
    if not person:
        raise HTTPException(status_code=404, detail="Registered person not found.")

    added = 0
    for f in files:
        raw = await f.read()
        arr = np.frombuffer(raw, dtype=np.uint8)
        img_bgr = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if img_bgr is None:
            continue
        _save_and_enroll_face(db, person, img_bgr)
        added += 1

    if added == 0:
        raise HTTPException(status_code=400, detail="No valid face detected in uploaded image(s).")

    db.commit()
    db.refresh(person)
    sync_face_gallery_from_db()
    return _serialize_person(person)


@router.post("/capture-from-camera")
def register_from_live_camera(
    camera_id: int = Form(...),
    name: str = Form(...),
    category: str = Form("Authorized"),
    description: Optional[str] = Form(None),
    alert_on_sight: bool = Form(False),
    restricted_zone_exempt: bool = Form(True),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    worker = stream_manager.get_worker(camera_id)
    if not worker or not worker.running:
        raise HTTPException(status_code=400, detail="Selected camera is not running.")
    frame = worker.get_latest_frame_bgr()
    if frame is None:
        raise HTTPException(status_code=503, detail="No live camera frame available.")

    person = RegisteredPerson(
        name=name.strip(),
        category=category.strip(),
        description=description.strip() if description else None,
        alert_on_sight=alert_on_sight,
        restricted_zone_exempt=restricted_zone_exempt,
    )
    db.add(person)
    db.flush()

    try:
        _save_and_enroll_face(db, person, frame)
    except HTTPException:
        db.rollback()
        raise

    db.add(
        ActivityLog(
            user_id=current_user.id,
            action="PERSON_WEBCAM_ENROLLED",
            actor=current_user.full_name,
            details=f"Captured & enrolled '{person.name}' from live camera #{camera_id}.",
            severity="INFO",
        )
    )
    db.commit()
    db.refresh(person)
    sync_face_gallery_from_db()
    return _serialize_person(person)


@router.put("/{person_id}")
def update_person(
    person_id: int,
    payload: PersonUpdate,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    person = db.query(RegisteredPerson).filter(RegisteredPerson.id == person_id).first()
    if not person:
        raise HTTPException(status_code=404, detail="Registered person not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(person, k, v)
    db.commit()
    db.refresh(person)
    sync_face_gallery_from_db()
    return _serialize_person(person)


@router.delete("/{person_id}")
def delete_person(person_id: int, db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    person = db.query(RegisteredPerson).filter(RegisteredPerson.id == person_id).first()
    if not person:
        raise HTTPException(status_code=404, detail="Registered person not found.")
    for emb in person.embeddings:
        fname = Path(emb.image_path).name
        p = Path(get_settings().KNOWN_PERSONS_DIR) / fname
        if p.exists():
            p.unlink(missing_ok=True)
    db.delete(person)
    db.commit()
    sync_face_gallery_from_db()
    return {"success": True}


@router.delete("/{person_id}/photos/{photo_id}")
def delete_person_photo(
    person_id: int,
    photo_id: int,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    emb = db.query(FaceEmbedding).filter(FaceEmbedding.id == photo_id, FaceEmbedding.person_id == person_id).first()
    if not emb:
        raise HTTPException(status_code=404, detail="Photo embedding not found.")
    fname = Path(emb.image_path).name
    p = Path(get_settings().KNOWN_PERSONS_DIR) / fname
    if p.exists():
        p.unlink(missing_ok=True)
    db.delete(emb)
    db.commit()
    sync_face_gallery_from_db()
    return {"success": True}


@router.get("/{person_id}/history")
def person_recognition_history(
    person_id: int,
    limit: int = 30,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    events = (
        db.query(DetectionEvent)
        .filter(DetectionEvent.person_id == person_id)
        .order_by(DetectionEvent.created_at.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "id": e.id,
            "event_uid": e.event_uid,
            "event_type": e.event_type,
            "confidence": e.confidence,
            "camera_id": e.camera_id,
            "description": e.description,
            "created_at": e.created_at.isoformat(),
        }
        for e in events
    ]
