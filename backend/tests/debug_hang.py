"""Debug: find exactly where TestClient hangs."""
import os
import sys
import time

os.environ["TESTING"] = "true"
os.environ["MOCK_OTP_MODE"] = "true"
os.environ["ENVIRONMENT"] = "development"
os.environ["DATABASE_URL"] = "sqlite:///test_debug.db"

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BACKEND_DIR)

print(f"[{time.time():.1f}] Starting imports...")

print(f"[{time.time():.1f}] Importing init_database...")
from app.database.init_db import init_database

print(f"[{time.time():.1f}] Calling init_database()...")
init_database()
print(f"[{time.time():.1f}] Database initialized.")

print(f"[{time.time():.1f}] Importing fastapi_app from app.main...")
from app.main import fastapi_app
print(f"[{time.time():.1f}] fastapi_app imported.")

print(f"[{time.time():.1f}] Creating TestClient...")
from fastapi.testclient import TestClient
print(f"[{time.time():.1f}] TestClient class imported, entering context...")

with TestClient(fastapi_app) as client:
    print(f"[{time.time():.1f}] TestClient context entered!")
    res = client.get("/")
    print(f"[{time.time():.1f}] GET / => {res.status_code}: {res.json()}")

print(f"[{time.time():.1f}] Done.")
