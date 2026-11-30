"""Test if TestClient context entry hangs."""
import os, sys, time
os.environ["TESTING"] = "true"
os.environ["MOCK_OTP_MODE"] = "true"
os.environ["ENVIRONMENT"] = "development"
os.environ["DATABASE_URL"] = "sqlite:///test_tc.db"
os.environ["YOLO_CONFIG_DIR"] = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models", "ultralytics_cfg")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database.init_db import init_database
init_database()

t0 = time.time()

# Test 1: FastAPI with NO lifespan
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.api import auth

print(f"[+{time.time()-t0:.1f}s] Test 1: TestClient with no lifespan...", flush=True)
app1 = FastAPI()
app1.include_router(auth.router)
with TestClient(app1) as c:
    print(f"[+{time.time()-t0:.1f}s] TestClient entered (no lifespan) ✓", flush=True)
    r = c.get("/")
    print(f"[+{time.time()-t0:.1f}s] GET / => {r.status_code}", flush=True)
print(f"[+{time.time()-t0:.1f}s] TestClient exited ✓", flush=True)

# Test 2: FastAPI WITH the actual lifespan from app.main
print(f"[+{time.time()-t0:.1f}s] Test 2: Importing app.main.fastapi_app...", flush=True)
from app.main import fastapi_app
print(f"[+{time.time()-t0:.1f}s] Imported. Entering TestClient context...", flush=True)
with TestClient(fastapi_app) as c:
    print(f"[+{time.time()-t0:.1f}s] TestClient entered (with lifespan) ✓", flush=True)
    r = c.get("/")
    print(f"[+{time.time()-t0:.1f}s] GET / => {r.status_code}: {r.json()}", flush=True)
print(f"[+{time.time()-t0:.1f}s] DONE", flush=True)
