"""Cameras & Restricted Zones API."""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
import time

from app.camera.stream_manager import stream_manager
from app.core.security import get_current_user
from app.database.base import get_db
from app.models.entities import ActivityLog, Camera, RestrictedZone, User
from app.schemas.api_schemas import (
    CameraCreate,
    CameraUpdate,
    RestrictedZoneCreate,
    RestrictedZoneUpdate,
)

router = APIRouter(prefix="/api/cameras", tags=["Cameras & Zones"])


def _serialize_camera(cam: Camera) -> dict:
    worker = stream_manager.get_worker(cam.id)
    return {
        "id": cam.id,
        "name": cam.name,
        "camera_type": cam.camera_type,
        "source": cam.source,
        "location": cam.location,
        "resolution_width": cam.resolution_width,
        "resolution_height": cam.resolution_height,
        "target_fps": cam.target_fps,
        "is_active": worker.running if worker else cam.is_active,
        "is_paused": worker.paused if worker else cam.is_paused,
        "status": worker.status if worker else cam.status,
        "fps": worker.fps if worker else 0.0,
        "inference_ms": worker.inference_ms if worker else 0.0,
        "is_recording": worker.is_recording if worker else False,
        "error": worker.last_error if worker else None,
        "zones": [
            {
                "id": z.id,
                "camera_id": z.camera_id,
                "name": z.name,
                "polygon_points": z.polygon_points,
                "zone_type": z.zone_type,
                "is_active": z.is_active,
                "trigger_for_unknown_only": z.trigger_for_unknown_only,
                "active_hours_start": z.active_hours_start,
                "active_hours_end": z.active_hours_end,
                "color": z.color,
            }
            for z in cam.zones
        ],
    }


@router.get("")
def list_cameras(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    cams = db.query(Camera).order_by(Camera.id.asc()).all()
    return [_serialize_camera(c) for c in cams]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_camera(
    payload: CameraCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    cam = Camera(**payload.model_dump(), is_active=False, status="OFFLINE")
    db.add(cam)
    db.add(
        ActivityLog(
            user_id=current_user.id,
            action="CAMERA_ADDED",
            actor=current_user.full_name,
            details=f"Added camera '{cam.name}' (type={cam.camera_type}, source={cam.source}).",
            severity="INFO",
        )
    )
    db.commit()
    db.refresh(cam)
    return _serialize_camera(cam)


@router.put("/{camera_id}")
def update_camera(
    camera_id: int,
    payload: CameraUpdate,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    cam = db.query(Camera).filter(Camera.id == camera_id).first()
    if not cam:
        raise HTTPException(status_code=404, detail="Camera not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(cam, k, v)
    db.commit()
    db.refresh(cam)
    return _serialize_camera(cam)


@router.delete("/{camera_id}")
def delete_camera(camera_id: int, db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    cam = db.query(Camera).filter(Camera.id == camera_id).first()
    if not cam:
        raise HTTPException(status_code=404, detail="Camera not found.")
    stream_manager.stop_camera(camera_id)
    db.delete(cam)
    db.commit()
    return {"success": True}


@router.post("/{camera_id}/start")
def start_camera(camera_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    cam = db.query(Camera).filter(Camera.id == camera_id).first()
    if not cam:
        raise HTTPException(status_code=404, detail="Camera not found.")
    cam.is_active = True
    cam.is_paused = False
    cam.status = "CONNECTING"
    db.add(
        ActivityLog(
            user_id=current_user.id,
            action="CAMERA_STARTED",
            actor=current_user.full_name,
            details=f"Started surveillance stream on {cam.name}.",
            severity="INFO",
        )
    )
    db.commit()
    stream_manager.start_camera(cam)
    db.refresh(cam)
    return _serialize_camera(cam)


@router.post("/{camera_id}/stop")
def stop_camera(camera_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    cam = db.query(Camera).filter(Camera.id == camera_id).first()
    if not cam:
        raise HTTPException(status_code=404, detail="Camera not found.")
    stream_manager.stop_camera(camera_id)
    cam.is_active = False
    cam.is_paused = False
    cam.status = "OFFLINE"
    db.add(
        ActivityLog(
            user_id=current_user.id,
            action="CAMERA_STOPPED",
            actor=current_user.full_name,
            details=f"Stopped surveillance stream on {cam.name}.",
            severity="INFO",
        )
    )
    db.commit()
    db.refresh(cam)
    return _serialize_camera(cam)


@router.post("/{camera_id}/pause")
def pause_resume_camera(
    camera_id: int,
    paused: bool = True,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    cam = db.query(Camera).filter(Camera.id == camera_id).first()
    if not cam:
        raise HTTPException(status_code=404, detail="Camera not found.")
    worker = stream_manager.get_worker(camera_id)
    if worker:
        worker.set_paused(paused)
    cam.is_paused = paused
    cam.status = "PAUSED" if paused else ("ONLINE" if cam.is_active else "OFFLINE")
    db.commit()
    db.refresh(cam)
    return _serialize_camera(cam)


@router.post("/{camera_id}/screenshot")
def capture_screenshot(camera_id: int, _user: User = Depends(get_current_user)):
    worker = stream_manager.get_worker(camera_id)
    if not worker or not worker.running:
        raise HTTPException(status_code=400, detail="Camera stream is not running.")
    result = worker.capture_screenshot()
    if not result:
        raise HTTPException(status_code=503, detail="No live frame available yet.")
    return result


@router.post("/{camera_id}/recording/start")
def start_recording(camera_id: int, _user: User = Depends(get_current_user)):
    worker = stream_manager.get_worker(camera_id)
    if not worker or not worker.running:
        raise HTTPException(status_code=400, detail="Camera stream is not running.")
    path = worker.start_recording()
    if not path:
        raise HTTPException(status_code=500, detail="Unable to initialize video recorder.")
    return {"is_recording": True, "recording_path": path}


@router.post("/{camera_id}/recording/stop")
def stop_recording(camera_id: int, _user: User = Depends(get_current_user)):
    worker = stream_manager.get_worker(camera_id)
    if not worker:
        raise HTTPException(status_code=404, detail="Camera worker not active.")
    path = worker.stop_recording()
    return {"is_recording": False, "recording_path": path}


@router.get("/{camera_id}/mjpeg")
def mjpeg_stream(camera_id: int):
    """Optional MJPEG HTTP stream fallback for any camera."""
    def frame_gen():
        while True:
            worker = stream_manager.get_worker(camera_id)
            if not worker or not worker.running:
                break
            jpg = worker.get_latest_jpeg()
            if jpg:
                yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + jpg + b"\r\n"
            time.sleep(0.05)

    return StreamingResponse(frame_gen(), media_type="multipart/x-mixed-replace; boundary=frame")


# ---------- Restricted Zones ----------
@router.get("/{camera_id}/zones")
def list_zones(camera_id: int, db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    zones = db.query(RestrictedZone).filter(RestrictedZone.camera_id == camera_id).all()
    return zones


@router.post("/zones", status_code=status.HTTP_201_CREATED)
def create_zone(
    payload: RestrictedZoneCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    cam = db.query(Camera).filter(Camera.id == payload.camera_id).first()
    if not cam:
        raise HTTPException(status_code=404, detail="Camera not found.")
    zone = RestrictedZone(
        camera_id=payload.camera_id,
        name=payload.name,
        polygon_points=[p.model_dump() for p in payload.polygon_points],
        zone_type=payload.zone_type,
        is_active=payload.is_active,
        trigger_for_unknown_only=payload.trigger_for_unknown_only,
        active_hours_start=payload.active_hours_start,
        active_hours_end=payload.active_hours_end,
        color=payload.color,
    )
    db.add(zone)
    db.add(
        ActivityLog(
            user_id=current_user.id,
            action="ZONE_CREATED",
            actor=current_user.full_name,
            details=f"Created restricted zone '{zone.name}' on camera #{payload.camera_id}.",
            severity="INFO",
        )
    )
    db.commit()
    db.refresh(zone)
    return zone


@router.put("/zones/{zone_id}")
def update_zone(
    zone_id: int,
    payload: RestrictedZoneUpdate,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    zone = db.query(RestrictedZone).filter(RestrictedZone.id == zone_id).first()
    if not zone:
        raise HTTPException(status_code=404, detail="Zone not found.")
    data = payload.model_dump(exclude_unset=True)
    if "polygon_points" in data and data["polygon_points"] is not None:
        data["polygon_points"] = [p.model_dump() if hasattr(p, "model_dump") else p for p in data["polygon_points"]]
    for k, v in data.items():
        setattr(zone, k, v)
    db.commit()
    db.refresh(zone)
    return zone


@router.delete("/zones/{zone_id}")
def delete_zone(zone_id: int, db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    zone = db.query(RestrictedZone).filter(RestrictedZone.id == zone_id).first()
    if not zone:
        raise HTTPException(status_code=404, detail="Zone not found.")
    db.delete(zone)
    db.commit()
    return {"success": True}
