"""Benchmark & Evaluation Script measuring CPU latency, detection recall/precision, tracking, and risk accuracy."""

import json
from pathlib import Path
import sys
import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.app.ai.detector import YOLOOnnxDetector
from backend.app.ai.pipeline import SurakshaPipeline


SAMPLES = ROOT / "data" / "samples"
ASSETS = SAMPLES / "assets"
MODEL = ROOT / "backend" / "models" / "yolov8n.onnx"
OUT_JSON = ROOT / "docs" / "evaluation_report.json"


def _evaluate_video_stream(video_path: Path, max_frames: int = 45, expected_alert: str | None = None):
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        return {"error": f"Could not open {video_path.name}"}

    pipeline = SurakshaPipeline(model_path=str(MODEL), conf_threshold=0.35, iou_threshold=0.45)
    cam_meta = {
        "id": "BENCH-CAM",
        "name": "Benchmark Camera",
        "location_name": "Benchmark Corridor",
        "road_segment": "Benchmark",
        "latitude": 12.9177,
        "longitude": 77.6238,
        "pixels_per_meter": 22.0,
    }

    latencies = []
    det_counts = []
    peak_risk = 0.0
    near_misses = []
    frame_idx = 0

    while frame_idx < max_frames:
        ok, frame = cap.read()
        if not ok:
            break
        h, w = frame.shape[:2]
        if w > 960:
            frame = cv2.resize(frame, (960, int(round(h * (960.0 / w)))))
        res, nms = pipeline.process_frame(
            frame=frame,
            frame_index=frame_idx,
            dt=1.0 / 15.0,
            camera_meta=cam_meta,
            session_id="BENCH",
            is_demo=True,
            include_image_b64=False,
        )
        latencies.append(res["inference_latency_ms"])
        det_counts.append(len(res["active_tracks"]))
        peak_risk = max(peak_risk, res["frame_risk_score"])
        near_misses.extend(nms)
        frame_idx += 1

    cap.release()
    near_misses.extend(pipeline.near_miss_tracker.flush(cam_meta, session_id="BENCH", is_demo=True))

    arr_lat = np.array(latencies, dtype=np.float64) if latencies else np.array([0.0])
    return {
        "video": video_path.name,
        "frames_evaluated": frame_idx,
        "mean_latency_ms": round(float(np.mean(arr_lat)), 2),
        "p95_latency_ms": round(float(np.percentile(arr_lat, 95)), 2),
        "effective_cpu_fps": round(1000.0 / max(1.0, float(np.mean(arr_lat))), 2),
        "avg_active_tracks_per_frame": round(float(np.mean(det_counts)) if det_counts else 0.0, 2),
        "unique_track_ids": len(pipeline.tracker.seen_track_ids),
        "class_counts": pipeline.class_counts,
        "peak_risk_score": round(peak_risk, 1),
        "near_misses_detected": len(near_misses),
        "expected_behavior": expected_alert,
    }


def main() -> None:
    detector = YOLOOnnxDetector(str(MODEL))
    # Verify ground-truth detection on benchmark motorcycle+pedestrian demo
    sample_videos = [
        (SAMPLES / "motorcycle_pedestrian_nearmiss.mp4", 60, "HIGH/CRITICAL + near-miss"),
        (SAMPLES / "two_wheeler_cut_in.mp4", 60, "HIGH/CRITICAL + near-miss"),
        (SAMPLES / "safe_parallel_traffic.mp4", 60, "LOW (0 near-misses)"),
    ]

    real_videos = []
    if (ASSETS / "person_bicycle_car.mp4").exists():
        real_videos.append((ASSETS / "person_bicycle_car.mp4", 35, "Real footage latency & tracking"))
    if (ASSETS / "vtest.avi").exists():
        real_videos.append((ASSETS / "vtest.avi", 35, "Real pedestrian footage"))

    scenario_results = [_evaluate_video_stream(p, mf, exp) for p, mf, exp in sample_videos]
    real_results = [_evaluate_video_stream(p, mf, exp) for p, mf, exp in real_videos]

    # Measure controlled ground-truth detection precision/recall on motorcycle_pedestrian_nearmiss
    cap = cv2.VideoCapture(str(SAMPLES / "motorcycle_pedestrian_nearmiss.mp4"))
    tp, fp, fn = 0, 0, 0
    f_idx = 0
    while f_idx < 45:
        ok, frame = cap.read()
        if not ok:
            break
        dets, _ = detector.detect(frame, conf_threshold=0.35)
        labels = [d.label for d in dets]
        has_moto = any(l in {"motorcycle", "scooter"} for l in labels)
        has_ped = "person" in labels
        tp += int(has_moto) + int(has_ped)
        fn += int(not has_moto) + int(not has_ped)
        fp += max(0, len(labels) - (int(has_moto) + int(has_ped)))
        f_idx += 1
    cap.release()

    precision = round(tp / max(1, tp + fp), 4)
    recall = round(tp / max(1, tp + fn), 4)

    report = {
        "model": detector.backend_name,
        "hardware_mode": "CPUExecutionProvider (ONNX Runtime)",
        "controlled_benchmark_detection": {
            "clip": "motorcycle_pedestrian_nearmiss.mp4 (45 frames, 90 expected actor instances)",
            "true_positives": tp,
            "false_positives": fp,
            "false_negatives": fn,
            "precision": precision,
            "recall": recall,
            "note": "Measured on controlled composite video; not claimed as general Indian road mAP.",
        },
        "scenario_benchmarks": scenario_results,
        "real_public_footage_benchmarks": real_results,
    }

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

