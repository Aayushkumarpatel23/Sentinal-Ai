"""Pydantic schemas for SENTINEL AI REST APIs."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


# ---------- Auth ----------
class SendOTPRequest(BaseModel):
    country_code: str = "+91"
    mobile_number: str = Field(..., min_length=6, max_length=15)
    purpose: str = "login"  # login | register | recovery


class VerifyOTPRequest(BaseModel):
    country_code: str = "+91"
    mobile_number: str = Field(..., min_length=6, max_length=15)
    otp: str = Field(..., min_length=4, max_length=8)
    purpose: str = "login"


class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    country_code: str = "+91"
    mobile_number: str = Field(..., min_length=6, max_length=15)
    email: Optional[str] = None
    password: str = Field(..., min_length=6, max_length=128)
    otp: Optional[str] = None


class PasswordLoginRequest(BaseModel):
    country_code: str = "+91"
    mobile_number: str = Field(..., min_length=6, max_length=15)
    password: str = Field(..., min_length=4, max_length=128)


class ResetPasswordRequest(BaseModel):
    country_code: str = "+91"
    mobile_number: str = Field(..., min_length=6, max_length=15)
    otp: str = Field(..., min_length=4, max_length=8)
    new_password: str = Field(..., min_length=6, max_length=128)


class UpdateProfileRequest(BaseModel):
    full_name: Optional[str] = None
    email: Optional[str] = None


class UserResponse(BaseModel):
    id: int
    full_name: str
    country_code: str
    mobile_number: str
    email: Optional[str] = None
    role: str
    is_verified: bool
    created_at: datetime

    class Config:
        from_attributes = True


# ---------- Cameras & Zones ----------
class CameraCreate(BaseModel):
    name: str
    camera_type: str = "webcam"
    source: str = "0"
    location: str = "Perimeter"
    resolution_width: int = 640
    resolution_height: int = 480
    target_fps: int = 24


class CameraUpdate(BaseModel):
    name: Optional[str] = None
    camera_type: Optional[str] = None
    source: Optional[str] = None
    location: Optional[str] = None
    resolution_width: Optional[int] = None
    resolution_height: Optional[int] = None
    target_fps: Optional[int] = None


class PolygonPoint(BaseModel):
    x: float = Field(..., ge=0.0, le=1.0)
    y: float = Field(..., ge=0.0, le=1.0)


class RestrictedZoneCreate(BaseModel):
    camera_id: int
    name: str
    polygon_points: List[PolygonPoint]
    zone_type: str = "restricted"
    is_active: bool = True
    trigger_for_unknown_only: bool = True
    active_hours_start: Optional[str] = None
    active_hours_end: Optional[str] = None
    color: str = "#ef4444"


class RestrictedZoneUpdate(BaseModel):
    name: Optional[str] = None
    polygon_points: Optional[List[PolygonPoint]] = None
    zone_type: Optional[str] = None
    is_active: Optional[bool] = None
    trigger_for_unknown_only: Optional[bool] = None
    active_hours_start: Optional[str] = None
    active_hours_end: Optional[str] = None
    color: Optional[str] = None


# ---------- Known Persons ----------
class PersonUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None
    alert_on_sight: Optional[bool] = None
    restricted_zone_exempt: Optional[bool] = None


# ---------- Events & Alerts ----------
class EventStatusUpdate(BaseModel):
    status: str  # OPEN | REVIEWED | RESOLVED


# ---------- Settings & Emergency Contacts ----------
class DetectionSettingsUpdate(BaseModel):
    object_confidence: Optional[float] = Field(None, ge=0.1, le=0.99)
    weapon_confidence: Optional[float] = Field(None, ge=0.1, le=0.99)
    face_similarity_threshold: Optional[float] = Field(None, ge=0.15, le=0.95)
    loitering_seconds: Optional[float] = Field(None, ge=2.0, le=300.0)
    fall_angle_threshold: Optional[float] = Field(None, ge=25.0, le=85.0)
    motion_spike_threshold: Optional[float] = Field(None, ge=15.0, le=300.0)
    crowd_count_threshold: Optional[int] = Field(None, ge=2, le=50)
    frame_skip: Optional[int] = Field(None, ge=1, le=10)
    alert_cooldown_seconds: Optional[int] = Field(None, ge=3, le=600)
    sms_cooldown_seconds: Optional[int] = Field(None, ge=10, le=3600)
    enable_object_detection: Optional[bool] = None
    enable_face_recognition: Optional[bool] = None
    enable_weapon_detection: Optional[bool] = None
    enable_activity_detection: Optional[bool] = None
    enable_restricted_zones: Optional[bool] = None
    sms_on_intrusion: Optional[bool] = None
    sms_on_weapon: Optional[bool] = None
    sms_on_suspicious_activity: Optional[bool] = None
    sms_on_unauthorized: Optional[bool] = None
    privacy_mode: Optional[bool] = None
    evidence_retention_days: Optional[int] = Field(None, ge=1, le=3650)
    restrict_sensitive_evidence: Optional[bool] = None
    monitoring_schedule_enabled: Optional[bool] = None
    after_hours_start: Optional[str] = None
    after_hours_end: Optional[str] = None


class EmergencyContactCreate(BaseModel):
    name: str
    country_code: str = "+91"
    mobile_number: str
    role: str = "Security Officer"
    is_active: bool = True
