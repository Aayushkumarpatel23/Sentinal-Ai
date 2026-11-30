"""Quick timing: how long does importing the heavy modules take?"""
import os, sys, time
os.environ["TESTING"] = "true"
os.environ["MOCK_OTP_MODE"] = "true"
os.environ["ENVIRONMENT"] = "development"
os.environ["DATABASE_URL"] = "sqlite:///test_timing.db"
os.environ["YOLO_CONFIG_DIR"] = str(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models", "ultralytics_cfg"))

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

t0 = time.time()
print(f"[+0.0s] start cv2 import")
import cv2
print(f"[+{time.time()-t0:.1f}s] cv2 done")

print(f"[+{time.time()-t0:.1f}s] start numpy import")
import numpy
print(f"[+{time.time()-t0:.1f}s] numpy done")

print(f"[+{time.time()-t0:.1f}s] start ultralytics import")
from ultralytics import YOLO
print(f"[+{time.time()-t0:.1f}s] ultralytics done")

print(f"[+{time.time()-t0:.1f}s] start insightface import")
from insightface.app import FaceAnalysis
print(f"[+{time.time()-t0:.1f}s] insightface done")

print(f"[+{time.time()-t0:.1f}s] start app.main import")
from app.database.init_db import init_database
init_database()
from app.main import fastapi_app
print(f"[+{time.time()-t0:.1f}s] app.main done")

print(f"[+{time.time()-t0:.1f}s] TestClient context enter")
from fastapi.testclient import TestClient
with TestClient(fastapi_app) as c:
    print(f"[+{time.time()-t0:.1f}s] TestClient ready!")
    r = c.get("/")
    print(f"[+{time.time()-t0:.1f}s] GET / => {r.status_code}")
print(f"[+{time.time()-t0:.1f}s] DONE")
