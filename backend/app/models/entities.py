"""SQLAlchemy ORM models for SENTINEL AI."""

from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    LargeBinary,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.database.base import Base


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(120), nullable=False)
    country_code = Column(String(10), default="+91", nullable=False)
    mobile_number = Column(String(20), unique=True, index=True, nullable=False)  # E.164 e.g. +919876543210
    email = Column(String(180), nullable=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(30), default="admin", nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)
    avatar_url = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class OTPVerification(Base):
    __tablename__ = "otp_verifications"

    id = Column(Integer, primary_key=True, index=True)
    mobile_number = Column(String(20), index=True, nullable=False)
    purpose = Column(String(30), default="login", nullable=False)  # login | register | recovery
    otp_hash = Column(String(255), nullable=False)
    is_used = Column(Boolean, default=False, nullable=False)
    attempts = Column(Integer, default=0, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class RegisteredPerson(Base):
    __tablename__ = "registered_persons"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False, index=True)
    category = Column(String(60), default="Authorized", nullable=False)  # Family, Staff, Security, VIP, Watchlist
    description = Column(Text, nullable=True)
    alert_on_sight = Column(Boolean, default=False, nullable=False)  # Exception: trigger alert even if known
    restricted_zone_exempt = Column(Boolean, default=True, nullable=False)
    last_detected_at = Column(DateTime(timezone=True), nullable=True)
    detection_count = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    embeddings = relationship("FaceEmbedding", back_populates="person", cascade="all, delete-orphan")


class FaceEmbedding(Base):
    __tablename__ = "face_embeddings"

    id = Column(Integer, primary_key=True, index=True)
    person_id = Column(Integer, ForeignKey("registered_persons.id", ondelete="CASCADE"), nullable=False, index=True)
    image_path = Column(String(255), nullable=False)
    embedding_bytes = Column(LargeBinary, nullable=False)  # float32 numpy bytes (512-d normalized)
    embedding_dim = Column(Integer, default=512, nullable=False)
    det_score = Column(Float, default=0.0, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    person = relationship("RegisteredPerson", back_populates="embeddings")


class Camera(Base):
    __tablename__ = "cameras"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    camera_type = Column(String(30), default="webcam", nullable=False)  # webcam | usb | rtsp | ip
    source = Column(String(255), default="0", nullable=False)  # "0", "1", or rtsp://...
    location = Column(String(150), default="Main Entry", nullable=False)
    resolution_width = Column(Integer, default=640, nullable=False)
    resolution_height = Column(Integer, default=480, nullable=False)
    target_fps = Column(Integer, default=24, nullable=False)
    is_active = Column(Boolean, default=False, nullable=False)
    is_paused = Column(Boolean, default=False, nullable=False)
    status = Column(String(30), default="OFFLINE", nullable=False)  # ONLINE | OFFLINE | PAUSED | ERROR
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    zones = relationship("RestrictedZone", back_populates="camera", cascade="all, delete-orphan")
    events = relationship("DetectionEvent", back_populates="camera")


class RestrictedZone(Base):
    __tablename__ = "restricted_zones"

    id = Column(Integer, primary_key=True, index=True)
    camera_id = Column(Integer, ForeignKey("cameras.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(120), nullable=False)
    # List of normalized points [{"x": 0.1, "y": 0.2}, ...]
    polygon_points = Column(JSON, nullable=False)
    zone_type = Column(String(40), default="restricted", nullable=False)  # restricted | loitering | perimeter
    is_active = Column(Boolean, default=True, nullable=False)
    trigger_for_unknown_only = Column(Boolean, default=True, nullable=False)
    active_hours_start = Column(String(10), nullable=True)  # e.g. "22:00"
    active_hours_end = Column(String(10), nullable=True)    # e.g. "06:00"
    color = Column(String(30), default="#ef4444", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    camera = relationship("Camera", back_populates="zones")


class DetectionEvent(Base):
    __tablename__ = "detection_events"

    id = Column(Integer, primary_key=True, index=True)
    event_uid = Column(String(40), unique=True, index=True, nullable=False)
    camera_id = Column(Integer, ForeignKey("cameras.id", ondelete="SET NULL"), nullable=True, index=True)
    event_type = Column(String(60), index=True, nullable=False)  # INTRUSION | WEAPON_DETECTED | SUSPICIOUS_ACTIVITY | KNOWN_PERSON | UNKNOWN_PERSON | FALL_DETECTED | FIGHTING | LOITERING | CROWD_ANOMALY | AFTER_HOURS
    category = Column(String(40), nullable=False)  # weapon | intrusion | activity | face | object
    severity = Column(String(20), index=True, default="MEDIUM", nullable=False)  # LOW | MEDIUM | HIGH | CRITICAL
    label = Column(String(120), nullable=False)
    confidence = Column(Float, default=0.0, nullable=False)
    person_id = Column(Integer, ForeignKey("registered_persons.id", ondelete="SET NULL"), nullable=True)
    person_name = Column(String(120), nullable=True)
    is_known_person = Column(Boolean, default=False, nullable=False)
    track_id = Column(Integer, nullable=True)
    zone_name = Column(String(120), nullable=True)
    description = Column(Text, nullable=False)
    metadata_json = Column(JSON, nullable=True)
    status = Column(String(30), default="OPEN", nullable=False)  # OPEN | REVIEWED | RESOLVED
    reviewed_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, index=True, nullable=False)

    camera = relationship("Camera", back_populates="events")
    alerts = relationship("SecurityAlert", back_populates="event", cascade="all, delete-orphan")
    evidence_images = relationship("EvidenceImage", back_populates="event", cascade="all, delete-orphan")


class SecurityAlert(Base):
    __tablename__ = "security_alerts"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("detection_events.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(160), nullable=False)
    message = Column(Text, nullable=False)
    severity = Column(String(20), index=True, nullable=False)
    is_acknowledged = Column(Boolean, default=False, nullable=False)
    acknowledged_at = Column(DateTime(timezone=True), nullable=True)
    sms_dispatched = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, index=True, nullable=False)

    event = relationship("DetectionEvent", back_populates="alerts")


class EvidenceImage(Base):
    __tablename__ = "evidence_images"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("detection_events.id", ondelete="SET NULL"), nullable=True, index=True)
    camera_id = Column(Integer, ForeignKey("cameras.id", ondelete="SET NULL"), nullable=True)
    file_path = Column(String(255), nullable=False)
    file_name = Column(String(180), nullable=False)
    capture_type = Column(String(40), default="auto_incident", nullable=False)  # auto_incident | manual_snapshot | weapon | intrusion | activity
    label = Column(String(120), nullable=True)
    confidence = Column(Float, default=0.0, nullable=False)
    is_protected = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, index=True, nullable=False)

    event = relationship("DetectionEvent", back_populates="evidence_images")


class SMSLog(Base):
    __tablename__ = "sms_logs"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("detection_events.id", ondelete="SET NULL"), nullable=True)
    recipient_number = Column(String(25), nullable=False)
    category = Column(String(40), nullable=False)  # otp | intrusion | weapon | activity | unauthorized
    message_body = Column(Text, nullable=False)
    provider = Column(String(30), default="mock", nullable=False)  # twilio | mock
    status = Column(String(30), default="SENT", nullable=False)  # SENT | FAILED | MOCK_SENT | COOLDOWN_SKIPPED
    provider_sid = Column(String(120), nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, index=True, nullable=False)


class EmergencyContact(Base):
    __tablename__ = "emergency_contacts"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    country_code = Column(String(10), default="+91", nullable=False)
    mobile_number = Column(String(20), nullable=False)
    role = Column(String(60), default="Primary Security", nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class DetectionSettings(Base):
    __tablename__ = "detection_settings"

    id = Column(Integer, primary_key=True, index=True)
    object_confidence = Column(Float, default=0.45, nullable=False)
    weapon_confidence = Column(Float, default=0.55, nullable=False)
    face_similarity_threshold = Column(Float, default=0.45, nullable=False)
    loitering_seconds = Column(Float, default=8.0, nullable=False)
    fall_angle_threshold = Column(Float, default=55.0, nullable=False)
    motion_spike_threshold = Column(Float, default=85.0, nullable=False)
    crowd_count_threshold = Column(Integer, default=4, nullable=False)
    frame_skip = Column(Integer, default=2, nullable=False)
    alert_cooldown_seconds = Column(Integer, default=20, nullable=False)
    sms_cooldown_seconds = Column(Integer, default=60, nullable=False)

    # Feature toggles
    enable_object_detection = Column(Boolean, default=True, nullable=False)
    enable_face_recognition = Column(Boolean, default=True, nullable=False)
    enable_weapon_detection = Column(Boolean, default=True, nullable=False)
    enable_activity_detection = Column(Boolean, default=True, nullable=False)
    enable_restricted_zones = Column(Boolean, default=True, nullable=False)

    # SMS category toggles
    sms_on_intrusion = Column(Boolean, default=True, nullable=False)
    sms_on_weapon = Column(Boolean, default=True, nullable=False)
    sms_on_suspicious_activity = Column(Boolean, default=True, nullable=False)
    sms_on_unauthorized = Column(Boolean, default=True, nullable=False)

    # Privacy & schedule
    privacy_mode = Column(Boolean, default=False, nullable=False)
    evidence_retention_days = Column(Integer, default=30, nullable=False)
    restrict_sensitive_evidence = Column(Boolean, default=False, nullable=False)
    monitoring_schedule_enabled = Column(Boolean, default=False, nullable=False)
    after_hours_start = Column(String(10), default="22:00", nullable=False)
    after_hours_end = Column(String(10), default="06:00", nullable=False)

    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class ActivityLog(Base):
    __tablename__ = "activity_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    action = Column(String(80), nullable=False, index=True)
    actor = Column(String(120), default="SYSTEM", nullable=False)
    details = Column(Text, nullable=False)
    severity = Column(String(20), default="INFO", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, index=True, nullable=False)
