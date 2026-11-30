"""Detection Settings, SMS Configuration, Emergency Contacts, Privacy Mode, and SMS Logs API."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import get_current_user
from app.database.base import get_db
from app.models.entities import ActivityLog, DetectionSettings, EmergencyContact, SMSLog, User
from app.schemas.api_schemas import DetectionSettingsUpdate, EmergencyContactCreate
from app.services.sms_service import normalize_phone, send_sms

router = APIRouter(prefix="/api/settings", tags=["Settings & SMS"])


@router.get("/detection")
def get_detection_settings(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    row = db.query(DetectionSettings).first()
    if not row:
        row = DetectionSettings()
        db.add(row)
        db.commit()
        db.refresh(row)
    return row


@router.put("/detection")
def update_detection_settings(
    payload: DetectionSettingsUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    row = db.query(DetectionSettings).first()
    if not row:
        row = DetectionSettings()
        db.add(row)
        db.flush()

    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(row, k, v)

    db.add(
        ActivityLog(
            user_id=current_user.id,
            action="SETTINGS_UPDATED",
            actor=current_user.full_name,
            details="Updated AI detection thresholds, privacy, or SMS alert configuration.",
            severity="INFO",
        )
    )
    db.commit()
    db.refresh(row)
    return row


@router.get("/contacts")
def list_emergency_contacts(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    return db.query(EmergencyContact).order_by(EmergencyContact.created_at.desc()).all()


@router.post("/contacts", status_code=status.HTTP_201_CREATED)
def add_emergency_contact(
    payload: EmergencyContactCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    full_phone = normalize_phone(payload.country_code, payload.mobile_number)
    contact = EmergencyContact(
        name=payload.name.strip(),
        country_code=payload.country_code.strip(),
        mobile_number=full_phone,
        role=payload.role.strip(),
        is_active=payload.is_active,
    )
    db.add(contact)
    db.add(
        ActivityLog(
            user_id=current_user.id,
            action="CONTACT_ADDED",
            actor=current_user.full_name,
            details=f"Added SMS emergency contact '{contact.name}' ({full_phone}).",
            severity="INFO",
        )
    )
    db.commit()
    db.refresh(contact)
    return contact


@router.patch("/contacts/{contact_id}/toggle")
def toggle_emergency_contact(contact_id: int, db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    contact = db.query(EmergencyContact).filter(EmergencyContact.id == contact_id).first()
    if not contact:
        raise HTTPException(status_code=404, detail="Emergency contact not found.")
    contact.is_active = not contact.is_active
    db.commit()
    db.refresh(contact)
    return contact


@router.delete("/contacts/{contact_id}")
def delete_emergency_contact(contact_id: int, db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    contact = db.query(EmergencyContact).filter(EmergencyContact.id == contact_id).first()
    if not contact:
        raise HTTPException(status_code=404, detail="Emergency contact not found.")
    db.delete(contact)
    db.commit()
    return {"success": True}


@router.get("/sms-logs")
def get_sms_logs(limit: int = 50, db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    settings = get_settings()
    logs = db.query(SMSLog).order_by(SMSLog.created_at.desc()).limit(limit).all()
    return {
        "gateway_configured": settings.twilio_configured,
        "mock_mode": (not settings.twilio_configured) and settings.MOCK_OTP_MODE,
        "logs": [
            {
                "id": l.id,
                "recipient_number": l.recipient_number,
                "category": l.category,
                "message_body": l.message_body,
                "provider": l.provider,
                "status": l.status,
                "error_message": l.error_message,
                "created_at": l.created_at.isoformat(),
            }
            for l in logs
        ],
    }


@router.post("/sms-test")
def send_test_sms(
    mobile_number: str,
    country_code: str = "+91",
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    full_phone = normalize_phone(country_code, mobile_number)
    log = send_sms(
        db=db,
        recipient_number=full_phone,
        message_body="SENTINEL AI TEST: Alert notification pipeline is operational.",
        category="test",
        bypass_cooldown=True,
    )
    return {"status": log.status, "provider": log.provider, "recipient": log.recipient_number, "error": log.error_message}
