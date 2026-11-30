"""Twilio SMS gateway & development mock OTP/alert service with cooldown and delivery logs."""

from datetime import datetime, timedelta, timezone
from typing import Dict, Optional, Tuple
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.logging_config import logger
from app.models.entities import DetectionSettings, EmergencyContact, SMSLog

# In-memory cooldown tracker: (recipient, category) -> last_sent_utc
_sms_cooldown_cache: Dict[Tuple[str, str], datetime] = {}


def normalize_phone(country_code: str, mobile_number: str) -> str:
    cc = country_code.strip()
    if not cc.startswith("+"):
        cc = f"+{cc}"
    digits = "".join(ch for ch in mobile_number if ch.isdigit())
    # Strip leading zero if local number starts with 0
    if digits.startswith("0") and len(digits) > 10:
        digits = digits.lstrip("0")
    if mobile_number.strip().startswith("+"):
        return "+" + "".join(ch for ch in mobile_number if ch.isdigit())
    return f"{cc}{digits}"


def send_sms(
    db: Session,
    recipient_number: str,
    message_body: str,
    category: str = "alert",
    event_id: Optional[int] = None,
    bypass_cooldown: bool = False,
) -> SMSLog:
    settings = get_settings()
    now = datetime.now(timezone.utc)

    # Check SMS cooldown for security alerts (not OTPs)
    if not bypass_cooldown:
        det_settings = db.query(DetectionSettings).first()
        cooldown_secs = det_settings.sms_cooldown_seconds if det_settings else 60
        cache_key = (recipient_number, category)
        last_sent = _sms_cooldown_cache.get(cache_key)
        if last_sent and (now - last_sent) < timedelta(seconds=cooldown_secs):
            log_entry = SMSLog(
                event_id=event_id,
                recipient_number=recipient_number,
                category=category,
                message_body=message_body,
                provider="twilio" if settings.twilio_configured else "mock",
                status="COOLDOWN_SKIPPED",
                error_message=f"Skipped due to {cooldown_secs}s alert cooldown",
            )
            db.add(log_entry)
            db.commit()
            db.refresh(log_entry)
            return log_entry

    # Live Twilio SMS if credentials are configured
    if settings.twilio_configured:
        try:
            from twilio.rest import Client

            client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
            msg = client.messages.create(
                body=message_body,
                from_=settings.TWILIO_FROM_NUMBER,
                to=recipient_number,
            )
            _sms_cooldown_cache[(recipient_number, category)] = now
            log_entry = SMSLog(
                event_id=event_id,
                recipient_number=recipient_number,
                category=category,
                message_body=message_body,
                provider="twilio",
                status="SENT",
                provider_sid=msg.sid,
            )
            db.add(log_entry)
            db.commit()
            db.refresh(log_entry)
            logger.info("Twilio SMS sent to %s (SID: %s)", recipient_number, msg.sid)
            return log_entry
        except Exception as exc:
            logger.error("Twilio SMS failed for %s: %s", recipient_number, exc)
            log_entry = SMSLog(
                event_id=event_id,
                recipient_number=recipient_number,
                category=category,
                message_body=message_body,
                provider="twilio",
                status="FAILED",
                error_message=str(exc),
            )
            db.add(log_entry)
            db.commit()
            db.refresh(log_entry)
            return log_entry

    # Development Mock SMS mode (when Twilio credentials are absent)
    if settings.ENVIRONMENT.lower() != "production" and settings.MOCK_OTP_MODE:
        _sms_cooldown_cache[(recipient_number, category)] = now
        logger.warning("[DEV MOCK SMS] To: %s | Category: %s | Body: %s", recipient_number, category, message_body)
        log_entry = SMSLog(
            event_id=event_id,
            recipient_number=recipient_number,
            category=category,
            message_body=message_body,
            provider="mock",
            status="MOCK_SENT",
            provider_sid="MOCK_DEV_GATEWAY",
        )
        db.add(log_entry)
        db.commit()
        db.refresh(log_entry)
        return log_entry

    # Production without SMS credentials
    log_entry = SMSLog(
        event_id=event_id,
        recipient_number=recipient_number,
        category=category,
        message_body=message_body,
        provider="none",
        status="FAILED",
        error_message="SMS gateway credentials not configured in production.",
    )
    db.add(log_entry)
    db.commit()
    db.refresh(log_entry)
    return log_entry


def dispatch_security_sms_to_contacts(
    db: Session,
    category: str,
    message_body: str,
    event_id: Optional[int] = None,
) -> int:
    """Send SMS alert to all active emergency contacts if category is enabled."""
    det_settings = db.query(DetectionSettings).first()
    if det_settings:
        if category == "intrusion" and not det_settings.sms_on_intrusion:
            return 0
        if category == "weapon" and not det_settings.sms_on_weapon:
            return 0
        if category == "activity" and not det_settings.sms_on_suspicious_activity:
            return 0
        if category == "unauthorized" and not det_settings.sms_on_unauthorized:
            return 0

    contacts = db.query(EmergencyContact).filter(EmergencyContact.is_active == True).all()
    sent_count = 0
    for contact in contacts:
        log = send_sms(
            db=db,
            recipient_number=contact.mobile_number,
            message_body=message_body,
            category=category,
            event_id=event_id,
            bypass_cooldown=False,
        )
        if log.status in ("SENT", "MOCK_SENT"):
            sent_count += 1
    return sent_count
