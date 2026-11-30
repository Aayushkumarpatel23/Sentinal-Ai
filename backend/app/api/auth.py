"""Authentication API: Mobile OTP, Registration, Password Login, Recovery, JWT Profile."""

from datetime import datetime, timedelta, timezone
import secrets
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import create_access_token, get_current_user, hash_secret, verify_secret
from app.database.base import get_db
from app.models.entities import ActivityLog, EmergencyContact, OTPVerification, User
from app.schemas.api_schemas import (
    PasswordLoginRequest,
    RegisterRequest,
    ResetPasswordRequest,
    SendOTPRequest,
    UpdateProfileRequest,
    UserResponse,
    VerifyOTPRequest,
)
from app.services.sms_service import normalize_phone, send_sms

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def _generate_otp_code() -> str:
    return f"{secrets.randbelow(900000) + 100000}"


@router.post("/send-otp")
def send_otp(payload: SendOTPRequest, db: Session = Depends(get_db)):
    settings = get_settings()
    full_phone = normalize_phone(payload.country_code, payload.mobile_number)

    existing_user = db.query(User).filter(User.mobile_number == full_phone).first()
    if payload.purpose == "login" and not existing_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No operator account found for this mobile number.")
    if payload.purpose == "recovery" and not existing_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found for recovery.")
    if payload.purpose == "register" and existing_user:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Mobile number is already registered.")

    # Invalidate previous unused OTPs for this phone & purpose
    db.query(OTPVerification).filter(
        OTPVerification.mobile_number == full_phone,
        OTPVerification.purpose == payload.purpose,
        OTPVerification.is_used == False,
    ).update({"is_used": True})

    otp_code = _generate_otp_code()
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.OTP_EXPIRE_MINUTES)
    otp_record = OTPVerification(
        mobile_number=full_phone,
        purpose=payload.purpose,
        otp_hash=hash_secret(otp_code),
        expires_at=expires_at,
    )
    db.add(otp_record)
    db.commit()

    sms_msg = f"SENTINEL AI verification code: {otp_code}. Valid for {settings.OTP_EXPIRE_MINUTES} minutes. Do not share."
    sms_log = send_sms(db, full_phone, sms_msg, category="otp", bypass_cooldown=True)

    response = {
        "success": True,
        "mobile_number": full_phone,
        "delivery_status": sms_log.status,
        "provider": sms_log.provider,
        "expires_in_minutes": settings.OTP_EXPIRE_MINUTES,
        "mock_otp_mode": False,
    }
    # Strictly expose mock OTP ONLY in non-production development when Twilio is not configured
    if settings.ENVIRONMENT.lower() != "production" and settings.MOCK_OTP_MODE and not settings.twilio_configured:
        response["mock_otp_mode"] = True
        response["dev_mock_otp"] = otp_code

    return response


def _verify_otp_record(db: Session, full_phone: str, otp: str, purpose: str) -> OTPVerification:
    now = datetime.now(timezone.utc)
    record = (
        db.query(OTPVerification)
        .filter(
            OTPVerification.mobile_number == full_phone,
            OTPVerification.purpose == purpose,
            OTPVerification.is_used == False,
        )
        .order_by(OTPVerification.created_at.desc())
        .first()
    )
    if not record:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No active OTP found. Request a new code.")

    exp = record.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if now > exp:
        record.is_used = True
        db.commit()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="OTP has expired. Please request a new code.")

    if record.attempts >= 5:
        record.is_used = True
        db.commit()
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Too many failed OTP attempts.")

    if not verify_secret(otp.strip(), record.otp_hash):
        record.attempts += 1
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid OTP code.")

    record.is_used = True
    db.commit()
    return record


@router.post("/verify-otp")
def verify_otp_login(payload: VerifyOTPRequest, db: Session = Depends(get_db)):
    full_phone = normalize_phone(payload.country_code, payload.mobile_number)
    _verify_otp_record(db, full_phone, payload.otp, payload.purpose)

    user = db.query(User).filter(User.mobile_number == full_phone).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User account not found.")

    user.is_verified = True
    db.add(
        ActivityLog(
            user_id=user.id,
            action="USER_OTP_LOGIN",
            actor=user.full_name,
            details=f"Operator logged in via SMS OTP ({full_phone}).",
            severity="INFO",
        )
    )
    db.commit()

    token = create_access_token(user.id, user.mobile_number, user.role)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": UserResponse.model_validate(user),
    }


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    full_phone = normalize_phone(payload.country_code, payload.mobile_number)
    if db.query(User).filter(User.mobile_number == full_phone).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Mobile number is already registered.")

    verified = False
    if payload.otp:
        _verify_otp_record(db, full_phone, payload.otp, "register")
        verified = True

    user = User(
        full_name=payload.full_name.strip(),
        country_code=payload.country_code.strip(),
        mobile_number=full_phone,
        email=payload.email.strip() if payload.email else None,
        password_hash=hash_secret(payload.password),
        role="admin",
        is_active=True,
        is_verified=verified,
    )
    db.add(user)
    db.flush()

    # Auto-register primary emergency contact if none exists for this number
    if not db.query(EmergencyContact).filter(EmergencyContact.mobile_number == full_phone).first():
        db.add(
            EmergencyContact(
                name=user.full_name,
                country_code=user.country_code,
                mobile_number=full_phone,
                role="Account Owner",
                is_active=True,
            )
        )

    db.add(
        ActivityLog(
            user_id=user.id,
            action="USER_REGISTERED",
            actor=user.full_name,
            details=f"Registered new operator account for {full_phone}.",
            severity="INFO",
        )
    )
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, user.mobile_number, user.role)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": UserResponse.model_validate(user),
    }


@router.post("/login")
def password_login(payload: PasswordLoginRequest, db: Session = Depends(get_db)):
    full_phone = normalize_phone(payload.country_code, payload.mobile_number)
    user = db.query(User).filter(User.mobile_number == full_phone, User.is_active == True).first()
    if not user or not verify_secret(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid mobile number or password.")

    db.add(
        ActivityLog(
            user_id=user.id,
            action="USER_LOGIN",
            actor=user.full_name,
            details=f"Operator signed in via password ({full_phone}).",
            severity="INFO",
        )
    )
    db.commit()

    token = create_access_token(user.id, user.mobile_number, user.role)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": UserResponse.model_validate(user),
    }


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    full_phone = normalize_phone(payload.country_code, payload.mobile_number)
    _verify_otp_record(db, full_phone, payload.otp, "recovery")

    user = db.query(User).filter(User.mobile_number == full_phone).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User account not found.")

    user.password_hash = hash_secret(payload.new_password)
    user.is_verified = True
    db.add(
        ActivityLog(
            user_id=user.id,
            action="PASSWORD_RESET",
            actor=user.full_name,
            details=f"Operator recovered account password via OTP ({full_phone}).",
            severity="WARNING",
        )
    )
    db.commit()
    return {"success": True, "message": "Password updated successfully. You can now sign in."}


@router.post("/logout")
def logout(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.add(
        ActivityLog(
            user_id=current_user.id,
            action="USER_LOGOUT",
            actor=current_user.full_name,
            details=f"Operator signed out ({current_user.mobile_number}).",
            severity="INFO",
        )
    )
    db.commit()
    return {"success": True, "message": "Logged out safely."}


@router.get("/me", response_model=UserResponse)
def get_profile(current_user: User = Depends(get_current_user)):
    return current_user


@router.put("/me", response_model=UserResponse)
def update_profile(
    payload: UpdateProfileRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
    if payload.email is not None:
        current_user.email = payload.email.strip() or None
    db.commit()
    db.refresh(current_user)
    return current_user
