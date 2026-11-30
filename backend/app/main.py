"""SENTINEL AI FastAPI + Socket.IO Main Application Entrypoint."""

import asyncio
from contextlib import asynccontextmanager
import os
from pathlib import Path
import threading
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import socketio

from app.api import analytics, auth, cameras, events, evidence, persons, settings as settings_api, system
from app.ai.model_manager import model_manager
from app.camera.stream_manager import stream_manager, sync_face_gallery_from_db
from app.core.config import get_settings
from app.core.logging_config import logger
from app.database.init_db import init_database

settings = get_settings()

sio = socketio.AsyncServer(
    async_mode="asgi",
    cors_allowed_origins="*",
    logger=False,
    engineio_logger=False,
)


@sio.event
async def connect(sid, _environ):
    logger.debug("Socket.IO client connected: %s", sid)
    await sio.emit("system_connected", {"status": "CONNECTED", "service": settings.APP_NAME}, to=sid)


@sio.event
async def disconnect(sid):
    logger.debug("Socket.IO client disconnected: %s", sid)


def _preload_ai_background():
    try:
        model_manager.load_all()
        count = sync_face_gallery_from_db()
        logger.info("AI background preload complete (known face embeddings=%d)", count)
    except Exception as exc:
        logger.error("Error during background AI preload: %s", exc)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    logger.info("Starting %s v%s (%s)", settings.APP_NAME, settings.APP_VERSION, settings.ENVIRONMENT)
    init_database()
    is_testing = os.environ.get("TESTING", "").lower() in ("1", "true", "yes")
    if not is_testing:
        loop = asyncio.get_running_loop()
        stream_manager.bind_socketio(sio, loop)
        threading.Thread(target=_preload_ai_background, daemon=True, name="ai-preload").start()
    else:
        logger.info("TESTING mode — skipping AI preload and Socket.IO binding")
    yield
    logger.info("Shutting down SENTINEL AI streams...")
    if not is_testing:
        stream_manager.stop_all()


fastapi_app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI-Powered Smart Security Camera & Intelligent Threat Detection Platform",
    lifespan=lifespan,
)

fastapi_app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list + ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount routers
fastapi_app.include_router(auth.router)
fastapi_app.include_router(cameras.router)
fastapi_app.include_router(persons.router)
fastapi_app.include_router(events.router)
fastapi_app.include_router(evidence.router)
fastapi_app.include_router(analytics.router)
fastapi_app.include_router(settings_api.router)
fastapi_app.include_router(system.router)

# Serve stored media files (evidence, known persons, recordings)
Path(settings.EVIDENCE_DIR).mkdir(parents=True, exist_ok=True)
Path(settings.KNOWN_PERSONS_DIR).mkdir(parents=True, exist_ok=True)
Path(settings.RECORDINGS_DIR).mkdir(parents=True, exist_ok=True)

fastapi_app.mount("/media/evidence", StaticFiles(directory=settings.EVIDENCE_DIR), name="evidence_media")
fastapi_app.mount("/media/known_persons", StaticFiles(directory=settings.KNOWN_PERSONS_DIR), name="known_persons_media")
fastapi_app.mount("/media/recordings", StaticFiles(directory=settings.RECORDINGS_DIR), name="recordings_media")


@fastapi_app.get("/")
def root():
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "OPERATIONAL",
        "docs": "/docs",
    }


# Combined ASGI application (FastAPI + Socket.IO)
app = socketio.ASGIApp(sio, other_asgi_app=fastapi_app)
