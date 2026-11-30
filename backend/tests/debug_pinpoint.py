"""Pinpoint exactly which line in app.main hangs."""
import os, sys, time
os.environ["TESTING"] = "true"
os.environ["MOCK_OTP_MODE"] = "true"
os.environ["ENVIRONMENT"] = "development"
os.environ["DATABASE_URL"] = "sqlite:///test_pinpoint.db"
os.environ["YOLO_CONFIG_DIR"] = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models", "ultralytics_cfg")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

t0 = time.time()

print(f"[+{time.time()-t0:.1f}s] Importing app.api modules one by one...", flush=True)
from app.api import auth
print(f"[+{time.time()-t0:.1f}s] auth done", flush=True)
from app.api import analytics
print(f"[+{time.time()-t0:.1f}s] analytics done", flush=True)
from app.api import cameras
print(f"[+{time.time()-t0:.1f}s] cameras done", flush=True)
from app.api import events
print(f"[+{time.time()-t0:.1f}s] events done", flush=True)
from app.api import evidence
print(f"[+{time.time()-t0:.1f}s] evidence done", flush=True)
from app.api import persons
print(f"[+{time.time()-t0:.1f}s] persons done", flush=True)
from app.api import settings as settings_api
print(f"[+{time.time()-t0:.1f}s] settings done", flush=True)
from app.api import system
print(f"[+{time.time()-t0:.1f}s] system done", flush=True)

print(f"[+{time.time()-t0:.1f}s] Importing socketio...", flush=True)
import socketio
print(f"[+{time.time()-t0:.1f}s] socketio done", flush=True)

print(f"[+{time.time()-t0:.1f}s] Creating AsyncServer...", flush=True)
sio = socketio.AsyncServer(async_mode="asgi", cors_allowed_origins="*", logger=False, engineio_logger=False)
print(f"[+{time.time()-t0:.1f}s] AsyncServer done", flush=True)

print(f"[+{time.time()-t0:.1f}s] Creating FastAPI app...", flush=True)
from fastapi import FastAPI
app = FastAPI(title="test")
print(f"[+{time.time()-t0:.1f}s] FastAPI done", flush=True)

print(f"[+{time.time()-t0:.1f}s] Creating ASGIApp...", flush=True)
combined = socketio.ASGIApp(sio, other_asgi_app=app)
print(f"[+{time.time()-t0:.1f}s] ASGIApp done", flush=True)

print(f"[+{time.time()-t0:.1f}s] ALL DONE!", flush=True)
