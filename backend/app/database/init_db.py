"""Database initialization, lightweight schema migration, and seed defaults."""

from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from app.core.logging_config import logger
from app.core.security import hash_secret
from app.database.base import Base, SessionLocal, engine
from app.models.entities import (
    ActivityLog,
    Camera,
    DetectionSettings,
    EmergencyContact,
    RestrictedZone,
    User,
)


def run_migrations():
    """Create missing tables and verify schema."""
    Base.metadata.create_all(bind=engine)
    inspector = inspect(engine)
    logger.info("Database tables verified: %s", ", ".join(inspector.get_table_names()))
    # Example forward-compatible column check for future migrations
    if "cameras" in inspector.get_table_names():
        cols = {c["name"] for c in inspector.get_columns("cameras")}
        if "is_paused" not in cols:
            with engine.begin() as conn:
                conn.execute(text("ALTER TABLE cameras ADD COLUMN is_paused BOOLEAN DEFAULT 0 NOT NULL"))


def seed_defaults(db: Session):
    """Seed initial camera, detection settings, and default operator if empty."""
    settings_row = db.query(DetectionSettings).first()
    if not settings_row:
        settings_row = DetectionSettings()
        db.add(settings_row)
        db.flush()

    camera_row = db.query(Camera).first()
    if not camera_row:
        camera_row = Camera(
            name="CAM-01 // Primary Laptop Optical Sensor",
            camera_type="webcam",
            source="0",
            location="Command Perimeter",
            resolution_width=640,
            resolution_height=480,
            target_fps=24,
            is_active=False,
            is_paused=False,
            status="OFFLINE",
        )
        db.add(camera_row)
        db.flush()

        # Default configurable restricted zone
        default_zone = RestrictedZone(
            camera_id=camera_row.id,
            name="Restricted Sector Alpha",
            polygon_points=[
                {"x": 0.15, "y": 0.25},
                {"x": 0.55, "y": 0.25},
                {"x": 0.55, "y": 0.85},
                {"x": 0.15, "y": 0.85},
            ],
            zone_type="restricted",
            is_active=False,  # Disabled until administrator arms/enables it
            trigger_for_unknown_only=True,
            color="#ef4444",
        )
        db.add(default_zone)

    # Seed an initial development operator account for seamless demo/testing
    if db.query(User).count() == 0:
        demo_user = User(
            full_name="Sentinel Commander",
            country_code="+91",
            mobile_number="+919999999999",
            email="commander@sentinel.ai",
            password_hash=hash_secret("Sentinel@2026"),
            role="admin",
            is_active=True,
            is_verified=True,
        )
        db.add(demo_user)
        db.add(
            EmergencyContact(
                name="Primary Security Desk",
                country_code="+91",
                mobile_number="+919999999999",
                role="Command Operator",
                is_active=True,
            )
        )
        db.add(
            ActivityLog(
                action="SYSTEM_BOOTSTRAP",
                actor="SYSTEM",
                details="Initialized SENTINEL AI database, optical sensor CAM-01, and default security policy.",
                severity="INFO",
            )
        )

    db.commit()


def init_database():
    run_migrations()
    db = SessionLocal()
    try:
        seed_defaults(db)
    finally:
        db.close()
