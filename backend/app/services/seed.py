"""Initializes default camera nodes and system settings without fabricating incidents."""

from sqlalchemy.orm import Session
from ..config import settings
from ..models import Camera, SystemSetting


DEFAULT_CAMERAS = [
    {
        "id": "CAM-BLR-01",
        "name": "Silk Board Junction North",
        "location_name": "Outer Ring Road & Hosur Rd, Bengaluru",
        "road_segment": "Silk Board Corridor",
        "latitude": 12.9177,
        "longitude": 77.6238,
        "status": "active",
        "is_calibrated": True,
        "pixels_per_meter": 22.0,
        "fps": 15.0,
    },
    {
        "id": "CAM-PUN-02",
        "name": "FC Road Pedestrian Crossing",
        "location_name": "Fergusson College Rd, Pune",
        "road_segment": "FC Road Market Zone",
        "latitude": 18.5225,
        "longitude": 73.8412,
        "status": "active",
        "is_calibrated": True,
        "pixels_per_meter": 24.0,
        "fps": 15.0,
    },
    {
        "id": "CAM-MUM-03",
        "name": "Dadar TT Two-Wheeler Merge",
        "location_name": "Dr. B. Ambedkar Rd, Dadar, Mumbai",
        "road_segment": "Dadar TT Junction",
        "latitude": 19.0176,
        "longitude": 72.8462,
        "status": "active",
        "is_calibrated": False,
        "pixels_per_meter": None,
        "fps": 15.0,
    },
    {
        "id": "CAM-DEL-04",
        "name": "ITO Crosswalk Approach",
        "location_name": "Bahadur Shah Zafar Marg, New Delhi",
        "road_segment": "ITO Signal Corridor",
        "latitude": 28.6289,
        "longitude": 77.2405,
        "status": "active",
        "is_calibrated": True,
        "pixels_per_meter": 20.0,
        "fps": 15.0,
    },
]

DEFAULT_SETTINGS = {
    "confidence_threshold": settings.confidence_threshold,
    "iou_threshold": settings.iou_threshold,
    "privacy_blur_default": settings.privacy_blur_default,
    "retain_raw_uploads": settings.retain_raw_uploads,
    "raw_retention_hours": settings.raw_retention_hours,
    "audio_alerts_enabled": True,
    "esp32_enabled": settings.esp32_enabled,
    "esp32_webhook_url": settings.esp32_webhook_url,
    "near_miss_risk_threshold": 60.0,
}


def seed_defaults(db: Session) -> None:
    """Seed camera registry and default settings idempotently."""
    for cam in DEFAULT_CAMERAS:
        if db.query(Camera).filter(Camera.id == cam["id"]).first() is None:
            db.add(Camera(**cam))

    if db.query(SystemSetting).filter(SystemSetting.key == "runtime_config").first() is None:
        db.add(SystemSetting(key="runtime_config", value_json=DEFAULT_SETTINGS))

    db.commit()


def get_runtime_settings(db: Session) -> dict:
    row = db.query(SystemSetting).filter(SystemSetting.key == "runtime_config").first()
    if row is None:
        return dict(DEFAULT_SETTINGS)
    merged = dict(DEFAULT_SETTINGS)
    merged.update(row.value_json or {})
    return merged

