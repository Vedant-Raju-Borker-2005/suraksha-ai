"""Settings, Privacy Retention, Hardware Bridge Test, and Model Evaluation API."""

import json
from pathlib import Path
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..auth import require_role
from ..config import BASE_DIR, settings
from ..database import get_db
from ..models import NearMissIncident, SystemSetting, VideoSession
from ..schemas import SystemSettingsPayload
from ..services.hardware_bridge import dispatch_esp32_alert
from ..services.seed import get_runtime_settings


router = APIRouter(prefix="/api/settings", tags=["settings"])


@router.get("")
def read_settings(db: Session = Depends(get_db)):
    return get_runtime_settings(db)


@router.put("")
def update_settings(
    payload: SystemSettingsPayload,
    db: Session = Depends(get_db),
    _user: dict = Depends(require_role("operator", "authority")),
):
    row = db.query(SystemSetting).filter(SystemSetting.key == "runtime_config").first()
    data = payload.model_dump()
    if row is None:
        row = SystemSetting(key="runtime_config", value_json=data)
        db.add(row)
    else:
        row.value_json = data
    db.commit()
    return data


@router.post("/hardware/test")
async def test_esp32_bridge(
    risk_level: str = "HIGH",
    db: Session = Depends(get_db),
    _user: dict = Depends(require_role("operator", "authority")),
):
    cfg = get_runtime_settings(db)
    return await dispatch_esp32_alert(
        enabled=bool(cfg.get("esp32_enabled", False)),
        webhook_url=str(cfg.get("esp32_webhook_url", "")),
        risk_level=risk_level.upper(),
        risk_score=72.0 if risk_level.upper() == "HIGH" else 90.0,
        message="SURAKSHA AI hardware verification signal",
        timeout_sec=settings.esp32_timeout_seconds,
    )


@router.post("/privacy/purge-uploads")
def purge_raw_uploads(
    db: Session = Depends(get_db),
    _user: dict = Depends(require_role("authority")),
):
    upload_path = Path(settings.upload_dir)
    deleted = 0
    if upload_path.exists():
        for p in upload_path.iterdir():
            if p.is_file():
                p.unlink(missing_ok=True)
                deleted += 1
    return {"purged_files": deleted, "upload_dir": str(upload_path)}


@router.post("/data/reset-demo")
def reset_demo_records(
    db: Session = Depends(get_db),
    _user: dict = Depends(require_role("authority")),
):
    """Delete recorded demo sessions and demo near-miss incidents."""
    del_inc = db.query(NearMissIncident).filter(NearMissIncident.is_demo_event.is_(True)).delete()
    del_sess = db.query(VideoSession).filter(VideoSession.is_demo.is_(True)).delete()
    db.commit()
    return {"deleted_demo_incidents": del_inc, "deleted_demo_sessions": del_sess}


@router.get("/evaluation")
def get_evaluation_report():
    """Return latest measured model & pipeline evaluation benchmark if generated."""
    report_file = BASE_DIR / "docs" / "evaluation_report.json"
    if not report_file.exists():
        return {
            "available": False,
            "message": "Run scripts/evaluate_pipeline.py to generate measured evaluation metrics.",
        }
    return {"available": True, "report": json.loads(report_file.read_text(encoding="utf-8"))}

