# SURAKSHA AI — Test & Evaluation Report

All metrics below were measured locally using `scripts/evaluate_pipeline.py` and `pytest` against `YOLOv8n-ONNX-CPU` (`backend/models/yolov8n.onnx`) on `CPUExecutionProvider`.

## 1. Automated Test Suite

- **Command**: `python -m pytest backend/tests -v`
- **Result**: **11 / 11 passed** in 4.99s (`test_collision_engine.py`, `test_tracker.py`, `test_near_miss.py`, `test_simulator.py`, `test_api.py`).
- **Frontend Build**: `cd frontend && npm run build` (`tsc -b && vite build`) — **0 TypeScript/Vite errors**.

## 2. Controlled Detection & Tracking Benchmark

- **Clip**: `data/samples/motorcycle_pedestrian_nearmiss.mp4` (first 45 frames, 90 expected actor instances)
- **True Positives**: 82
- **False Positives**: 18 (primarily rider torso co-detected as `person` overlapping the `motorcycle` bounding box — handled downstream by our rider self-pair exclusion rule)
- **False Negatives**: 8 (during brief mid-crossing occlusion)
- **Precision**: **0.8200**
- **Recall**: **0.9111**
- *Note*: Measured on controlled composite demo footage; not claimed as general open-road mAP.

## 3. End-to-End Scenario & Public Footage Latency Benchmarks

| Video | Type | Frames | Mean Latency (ms) | P95 Latency (ms) | Effective CPU FPS | Peak Risk Score | Near-Misses Logged |
|---|---|---:|---:|---:|---:|---:|---:|
| `motorcycle_pedestrian_nearmiss.mp4` | Controlled demo | 60 | 30.31 | 42.79 | 32.99 | 100.0 (`CRITICAL`) | 3 |
| `two_wheeler_cut_in.mp4` | Controlled demo | 60 | 20.52 | 29.62 | 48.73 | 94.3 (`CRITICAL`) | 3 |
| `safe_parallel_traffic.mp4` | Controlled baseline | 60 | 19.32 | 22.82 | 51.75 | 5.0 (`LOW`) | 0 |
| `person_bicycle_car.mp4` | Public footage (Intel IoT) | 35 | 18.49 | 23.40 | 54.07 | 0.0 (`LOW`) | 0 |
| `vtest.avi` | Public footage (OpenCV) | 35 | 21.98 | 31.87 | 45.50 | 94.3 (`CRITICAL`) | 6 |

## 4. False-Positive & False-Negative Analysis

- **False Positives Addressed**:
  1. *Parallel adjacent-lane traffic* (`safe_parallel_traffic.mp4`) achieved `5.0/100` (`LOW`) with **0 false near-misses**, proving our CPA + closing-velocity + heading-alignment filter avoids proximity-only false alarms.
  2. *Rider-on-motorcycle co-detection* is explicitly excluded as a self-pair in `CollisionEngine.evaluate_pair()`.
- **Known False-Negative / Edge Limitations**:
  1. Heavy occlusion (>65% bounding-box overlap) can briefly drop single-frame recall, mitigated via 2-stage ByteTrack association and Kalman coasting (`max_missed_frames=12`).
  2. Uncalibrated monocular cameras cannot yield physical meters; SURAKSHA AI labels these transparently as `ttc_is_calibrated = false` (pixel-kinematic proxy).

