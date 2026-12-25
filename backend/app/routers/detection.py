"""Video upload, sample demo processing, and live WebSocket webcam detection endpoints."""

import base64
import json
from pathlib import Path
from typing import Any, Dict, List, Optional
import uuid
import cv2
import numpy as np
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session
from ..ai.collision_engine import classify_risk_level
from ..ai.pipeline import SurakshaPipeline
from ..config import settings
from ..database import SessionLocal, get_db
from ..models import Camera, NearMissIncident, VideoSession
from ..schemas import VideoAnalysisSummaryOut
from ..services.hardware_bridge import dispatch_esp32_alert
from ..services.seed import get_runtime_settings


router = APIRouter(prefix="/api/video", tags=["video"])

ALLOWED_VIDEO_EXTS = {".mp4", ".avi", ".mov", ".mkv", ".webm"}


def _camera_to_meta(cam: Camera) -> Dict[str, Any]:
    return {
        "id": cam.id,
        "name": cam.name,
        "location_name": cam.location_name,
        "road_segment": cam.road_segment,
        "latitude": cam.latitude,
        "longitude": cam.longitude,
        "pixels_per_meter": cam.pixels_per_meter if cam.is_calibrated else None,
        "fps": cam.fps or 15.0,
    }


def _run_video_file(
    video_path: Path,
    camera: Camera,
    source_type: str,
    source_name: str,
    is_demo: bool,
    privacy_blur: Optional[bool],
    db: Session,
    max_sampled_frames: int = 90,
) -> VideoAnalysisSummaryOut:
    if not video_path.exists():
        raise HTTPException(status_code=404, detail=f"Video file not found: {video_path.name}")

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise HTTPException(status_code=400, detail="Could not decode video stream; file may be corrupted")

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    src_fps = float(cap.get(cv2.CAP_PROP_FPS) or 15.0)
    if src_fps <= 1.0 or src_fps > 120.0:
        src_fps = 15.0

    stride = max(1, total_frames // max_sampled_frames) if total_frames > max_sampled_frames else 1
    dt = stride / src_fps

    cfg = get_runtime_settings(db)
    use_blur = bool(cfg.get("privacy_blur_default", False)) if privacy_blur is None else privacy_blur

    pipeline = SurakshaPipeline(
        model_path=settings.model_path,
        conf_threshold=float(cfg.get("confidence_threshold", settings.confidence_threshold)),
        iou_threshold=float(cfg.get("iou_threshold", settings.iou_threshold)),
        near_miss_threshold=float(cfg.get("near_miss_risk_threshold", 60.0)),
        privacy_blur=use_blur,
    )

    session_id = f"SES-{uuid.uuid4().hex[:8].upper()}"
    cam_meta = _camera_to_meta(camera)

    timeline: List[Dict[str, Any]] = []
    key_frames: List[Dict[str, Any]] = []
    recorded_incidents: List[NearMissIncident] = []
    latencies: List[float] = []
    total_detections = 0
    peak_risk = 0.0
    latest_frame_payload: Optional[Dict[str, Any]] = None

    raw_idx = 0
    sampled_idx = 0
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            if raw_idx % stride != 0:
                raw_idx += 1
                continue

            # Resize very large 4K/1080p inputs down cleanly for fast CPU inference while preserving aspect
            h, w = frame.shape[:2]
            if w > 960:
                scale = 960.0 / w
                frame = cv2.resize(frame, (960, int(round(h * scale))))

            capture_img = (sampled_idx % 2 == 0) or (sampled_idx < 4)
            frame_res, new_nms = pipeline.process_frame(
                frame=frame,
                frame_index=sampled_idx,
                dt=dt,
                camera_meta=cam_meta,
                session_id=session_id,
                is_demo=is_demo,
                include_image_b64=capture_img,
            )

            latencies.append(frame_res["inference_latency_ms"])
            total_detections += len(frame_res["active_tracks"])
            if frame_res["frame_risk_score"] > peak_risk:
                peak_risk = frame_res["frame_risk_score"]

            timeline.append(
                {
                    "frame_index": sampled_idx,
                    "timestamp_sec": frame_res["timestamp_sec"],
                    "risk_score": frame_res["frame_risk_score"],
                    "risk_level": frame_res["frame_risk_level"],
                    "active_actors": len(frame_res["active_tracks"]),
                    "latency_ms": frame_res["inference_latency_ms"],
                }
            )

            if capture_img and frame_res["annotated_image_b64"] and len(key_frames) < 40:
                key_frames.append(
                    {
                        "frame_index": sampled_idx,
                        "timestamp_sec": frame_res["timestamp_sec"],
                        "risk_score": frame_res["frame_risk_score"],
                        "risk_level": frame_res["frame_risk_level"],
                        "active_alert_banner": frame_res["active_alert_banner"],
                        "active_tracks": frame_res["active_tracks"],
                        "pair_risks": frame_res["pair_risks"][:4],
                        "image_b64": frame_res["annotated_image_b64"],
                    }
                )

            for nm_dict in new_nms:
                inc = NearMissIncident(**nm_dict)
                db.add(inc)
                recorded_incidents.append(inc)

            latest_frame_payload = frame_res
            sampled_idx += 1
            raw_idx += 1
            if sampled_idx >= max_sampled_frames:
                break
    finally:
        cap.release()

    # Flush remaining active high-risk episodes
    for nm_dict in pipeline.near_miss_tracker.flush(cam_meta, session_id=session_id, is_demo=is_demo):
        inc = NearMissIncident(**nm_dict)
        db.add(inc)
        recorded_incidents.append(inc)

    peak_level = classify_risk_level(peak_risk)
    avg_lat = round(sum(latencies) / len(latencies), 2) if latencies else 0.0
    unique_tracks = len(pipeline.tracker.seen_track_ids)

    sess_row = VideoSession(
        id=session_id,
        camera_id=camera.id,
        source_type=source_type,
        source_name=source_name,
        is_demo=is_demo,
        status="completed",
        frames_processed=sampled_idx,
        total_road_users_detected=total_detections,
        unique_tracks=unique_tracks,
        peak_risk_score=round(peak_risk, 1),
        peak_risk_level=peak_level,
        avg_latency_ms=avg_lat,
        privacy_blur_applied=use_blur,
        timeline_json=timeline,
        class_counts_json=pipeline.class_counts,
        snapshot_frames_json=key_frames[:16],
    )
    db.add(sess_row)
    db.commit()

    return VideoAnalysisSummaryOut(
        session_id=session_id,
        camera_id=camera.id,
        source_type=source_type,
        source_name=source_name,
        is_demo=is_demo,
        detector_backend=pipeline.detector.backend_name,
        frames_processed=sampled_idx,
        total_road_users_detected=total_detections,
        unique_tracks=unique_tracks,
        peak_risk_score=round(peak_risk, 1),
        peak_risk_level=peak_level,
        avg_latency_ms=avg_lat,
        privacy_blur_applied=use_blur,
        near_miss_count=len(recorded_incidents),
        incident_ids=[i.incident_id for i in recorded_incidents],
        class_counts=pipeline.class_counts,
        timeline=timeline,
        key_frames=key_frames,
        latest_frame=latest_frame_payload,
    )


@router.get("/demos")
def list_demo_scenarios():
    samples_path = Path(settings.samples_dir)
    scenarios = [
        {
            "id": "motorcycle_pedestrian_nearmiss",
            "title": "Motorcycle & Crossing Pedestrian Near-Miss",
            "description": "Motorcycle approaches an urban crosswalk while a pedestrian steps across; real YOLOv8n ONNX detection + predictive CPA triggers HIGH/CRITICAL alert and records near-miss.",
            "camera_id": "CAM-BLR-01",
            "filename": "motorcycle_pedestrian_nearmiss.mp4",
        },
        {
            "id": "two_wheeler_cut_in",
            "title": "Two-Wheeler Diagonal Cut-In Ahead of Car",
            "description": "Motorcycle cuts across a passenger car lane at an urban merge.",
            "camera_id": "CAM-PUN-02",
            "filename": "two_wheeler_cut_in.mp4",
        },
        {
            "id": "safe_parallel_traffic",
            "title": "Safe Parallel Traffic Flow (Low-Risk Baseline)",
            "description": "Road users moving smoothly in parallel lanes; verifies low false-positive rate.",
            "camera_id": "CAM-DEL-04",
            "filename": "safe_parallel_traffic.mp4",
        },
    ]
    for s in scenarios:
        s["available"] = (samples_path / s["filename"]).exists()
    return {"scenarios": scenarios}


@router.post("/demo/{scenario_id}", response_model=VideoAnalysisSummaryOut)
async def run_demo_scenario(
    scenario_id: str,
    camera_id: Optional[str] = None,
    privacy_blur: Optional[bool] = None,
    db: Session = Depends(get_db),
):
    catalog = {s["id"]: s for s in list_demo_scenarios()["scenarios"]}
    if scenario_id not in catalog:
        raise HTTPException(status_code=404, detail=f"Unknown demo scenario: {scenario_id}")

    item = catalog[scenario_id]
    target_cam_id = camera_id or item["camera_id"]
    cam = db.query(Camera).filter(Camera.id == target_cam_id).first() or db.query(Camera).first()
    if cam is None:
        raise HTTPException(status_code=400, detail="No cameras configured")

    video_path = Path(settings.samples_dir) / item["filename"]
    summary = _run_video_file(
        video_path=video_path,
        camera=cam,
        source_type="demo",
        source_name=item["title"],
        is_demo=True,
        privacy_blur=privacy_blur,
        db=db,
    )

    cfg = get_runtime_settings(db)
    if summary.peak_risk_level in {"HIGH", "CRITICAL"}:
        await dispatch_esp32_alert(
            enabled=bool(cfg.get("esp32_enabled", False)),
            webhook_url=str(cfg.get("esp32_webhook_url", "")),
            risk_level=summary.peak_risk_level,
            risk_score=summary.peak_risk_score,
            message=f"Demo alert on {cam.name}: {summary.peak_risk_level}",
            timeout_sec=settings.esp32_timeout_seconds,
        )
    return summary


@router.post("/upload", response_model=VideoAnalysisSummaryOut)
async def upload_and_analyze_video(
    file: UploadFile = File(...),
    camera_id: str = Form(default="CAM-BLR-01"),
    privacy_blur: Optional[bool] = Form(default=None),
    db: Session = Depends(get_db),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="Missing filename")

    safe_name = Path(file.filename).name
    ext = Path(safe_name).suffix.lower()
    if ext not in ALLOWED_VIDEO_EXTS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported video format '{ext}'. Allowed: {sorted(ALLOWED_VIDEO_EXTS)}",
        )

    cam = db.query(Camera).filter(Camera.id == camera_id).first()
    if cam is None:
        raise HTTPException(status_code=404, detail=f"Camera '{camera_id}' not found")

    content = await file.read()
    max_bytes = settings.max_upload_mb * 1024 * 1024
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds maximum size limit of {settings.max_upload_mb} MB",
        )

    temp_path = Path(settings.upload_dir) / f"{uuid.uuid4().hex}_{safe_name}"
    temp_path.write_bytes(content)

    cfg = get_runtime_settings(db)
    try:
        summary = _run_video_file(
            video_path=temp_path,
            camera=cam,
            source_type="upload",
            source_name=safe_name,
            is_demo=False,
            privacy_blur=privacy_blur,
            db=db,
        )
    finally:
        if not bool(cfg.get("retain_raw_uploads", False)):
            temp_path.unlink(missing_ok=True)

    if summary.peak_risk_level in {"HIGH", "CRITICAL"}:
        await dispatch_esp32_alert(
            enabled=bool(cfg.get("esp32_enabled", False)),
            webhook_url=str(cfg.get("esp32_webhook_url", "")),
            risk_level=summary.peak_risk_level,
            risk_score=summary.peak_risk_score,
            message=f"Upload alert on {cam.name}: {summary.peak_risk_level}",
            timeout_sec=settings.esp32_timeout_seconds,
        )
    return summary


@router.get("/sessions/{session_id}")
def get_video_session(session_id: str, db: Session = Depends(get_db)):
    sess = db.query(VideoSession).filter(VideoSession.id == session_id).first()
    if sess is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return {
        "session_id": sess.id,
        "camera_id": sess.camera_id,
        "source_type": sess.source_type,
        "source_name": sess.source_name,
        "is_demo": sess.is_demo,
        "frames_processed": sess.frames_processed,
        "total_road_users_detected": sess.total_road_users_detected,
        "unique_tracks": sess.unique_tracks,
        "peak_risk_score": sess.peak_risk_score,
        "peak_risk_level": sess.peak_risk_level,
        "avg_latency_ms": sess.avg_latency_ms,
        "privacy_blur_applied": sess.privacy_blur_applied,
        "timeline": sess.timeline_json,
        "class_counts": sess.class_counts_json,
        "key_frames": sess.snapshot_frames_json,
        "created_at": sess.created_at,
    }


@router.websocket("/ws/live")
async def live_webcam_ws(websocket: WebSocket):
    """Real-time WebSocket endpoint for webcam / live frame stream analysis."""
    await websocket.accept()
    db = SessionLocal()
    cfg = get_runtime_settings(db)
    session_id = f"WS-{uuid.uuid4().hex[:8].upper()}"
    pipeline: Optional[SurakshaPipeline] = None
    frame_idx = 0

    try:
        while True:
            raw_text = await websocket.receive_text()
            msg = json.loads(raw_text)
            camera_id = msg.get("camera_id", "CAM-BLR-01")
            privacy_blur = bool(msg.get("privacy_blur", cfg.get("privacy_blur_default", False)))
            img_b64 = msg.get("image_b64", "")
            if "," in img_b64:
                img_b64 = img_b64.split(",", 1)[1]

            if not img_b64:
                await websocket.send_json({"error": "Empty frame payload"})
                continue

            if pipeline is None:
                pipeline = SurakshaPipeline(
                    model_path=settings.model_path,
                    conf_threshold=float(cfg.get("confidence_threshold", settings.confidence_threshold)),
                    iou_threshold=float(cfg.get("iou_threshold", settings.iou_threshold)),
                    near_miss_threshold=float(cfg.get("near_miss_risk_threshold", 60.0)),
                    privacy_blur=privacy_blur,
                )
            else:
                pipeline.privacy_blur = privacy_blur

            cam = db.query(Camera).filter(Camera.id == camera_id).first() or db.query(Camera).first()
            cam_meta = _camera_to_meta(cam) if cam else {
                "id": "CAM-WEBCAM",
                "name": "Live Webcam",
                "location_name": "Local Edge Camera",
                "road_segment": "Edge Feed",
                "latitude": 12.9716,
                "longitude": 77.5946,
                "pixels_per_meter": 20.0,
                "fps": 10.0,
            }

            img_bytes = base64.b64decode(img_b64)
            arr = np.frombuffer(img_bytes, dtype=np.uint8)
            frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
            if frame is None:
                await websocket.send_json({"error": "Failed to decode JPEG frame"})
                continue

            frame_res, new_nms = pipeline.process_frame(
                frame=frame,
                frame_index=frame_idx,
                dt=float(msg.get("dt", 0.12)),
                camera_meta=cam_meta,
                session_id=session_id,
                is_demo=False,
                include_image_b64=True,
            )

            if new_nms:
                for nm_dict in new_nms:
                    db.add(NearMissIncident(**nm_dict))
                db.commit()

            frame_idx += 1
            await websocket.send_json(frame_res)
    except WebSocketDisconnect:
        pass
    finally:
        db.close()

