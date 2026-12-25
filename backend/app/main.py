"""SURAKSHA AI FastAPI Application Entrypoint."""

from contextlib import asynccontextmanager
import logging
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .ai.detector import get_detector
from .config import settings
from .database import SessionLocal, init_db
from .routers import analytics, auth, cameras, detection, incidents, settings as settings_router, simulator
from .services.seed import seed_defaults


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("suraksha.api")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    db = SessionLocal()
    try:
        seed_defaults(db)
    finally:
        db.close()

    if Path(settings.model_path).exists():
        try:
            det = get_detector(settings.model_path, iou_threshold=settings.iou_threshold)
            logger.info("Preloaded AI detector backend: %s", det.backend_name)
        except Exception as exc:
            logger.warning("Failed to preload detector at startup: %s", exc)
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="AI-Powered Predictive Road Safety & Collision Prevention Platform",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(cameras.router)
app.include_router(detection.router)
app.include_router(incidents.router)
app.include_router(simulator.router)
app.include_router(analytics.router)
app.include_router(settings_router.router)


@app.get("/api/health")
def health_check():
    model_exists = Path(settings.model_path).exists()
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": settings.app_version,
        "model_ready": model_exists,
        "offline_capable": True,
        "mode": "cpu-onnx",
    }

