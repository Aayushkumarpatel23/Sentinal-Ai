"""Pytest fixtures for SENTINEL AI backend tests.

Creates a lightweight test FastAPI app that skips AI model loading and
camera stream infrastructure to avoid import-time GPU/OpenCV hangs.
"""

import os
import sys
from pathlib import Path
import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Use isolated test SQLite database
TEST_DB = BACKEND_DIR / "test_sentinel.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["MOCK_OTP_MODE"] = "true"
os.environ["ENVIRONMENT"] = "development"
os.environ["TESTING"] = "true"
os.environ.setdefault(
    "YOLO_CONFIG_DIR",
    str(BACKEND_DIR.parent / "models" / "ultralytics_cfg"),
)

from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.database.init_db import init_database  # noqa: E402
from app.api import (  # noqa: E402
    analytics,
    auth,
    cameras,
    events,
    evidence,
    persons,
    settings as settings_api,
    system,
)


def _build_test_app() -> FastAPI:
    """Create a minimal FastAPI app with no lifespan (no AI preload)."""
    test_app = FastAPI(title="SENTINEL AI Test")
    test_app.include_router(auth.router)
    test_app.include_router(cameras.router)
    test_app.include_router(persons.router)
    test_app.include_router(events.router)
    test_app.include_router(evidence.router)
    test_app.include_router(analytics.router)
    test_app.include_router(settings_api.router)
    test_app.include_router(system.router)
    return test_app


_test_fastapi_app = _build_test_app()


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    if TEST_DB.exists():
        TEST_DB.unlink()
    init_database()
    yield
    if TEST_DB.exists():
        try:
            TEST_DB.unlink()
        except Exception:
            pass


@pytest.fixture()
def client():
    with TestClient(_test_fastapi_app) as c:
        yield c


@pytest.fixture()
def auth_headers(client):
    res = client.post(
        "/api/auth/login",
        json={"country_code": "+91", "mobile_number": "9999999999", "password": "Sentinel@2026"},
    )
    assert res.status_code == 200, res.text
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
