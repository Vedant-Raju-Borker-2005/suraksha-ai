# SURAKSHA AI — Future Scalability Roadmap

## Phase 1 (Current): Edge-Ready MVP
- CPU-only YOLOv8n ONNX inference (`onnxruntime`) + SQLite/PostgreSQL + FastAPI + React Command Centre.
- Monocular `pixels_per_meter` calibration and optional ESP32 HTTP webhook bridge.

## Phase 2: Indian Traffic Fine-Tuning & Homography Calibration
- Fine-tune lightweight Apache-2.0 detector (RT-DETR / YOLO-NAS / YOLOv11) on **IDD (India Driving Dataset)** and **JAAD/PIE** for auto-rickshaws, e-rickshaws, triple-riding two-wheelers, and low-light monsoon conditions.
- Interactive 4-point ground-plane homography calibration tool in the UI for true bird's-eye metric speed and TTC estimation across tilted pole-mounted CCTV cameras.

## Phase 3: Distributed Edge Fleet & V2X Integration
- Deploy containerized edge workers (TensorRT / OpenVINO / ONNX) at intersections publishing only anonymized incident telemetry (no raw video streaming) via MQTT/Kafka to a central PostgreSQL/TimescaleDB authority cluster.
- Direct V2X / smart-signal controller integration to dynamically extend All-Red or Leading Pedestrian Intervals when a VRU conflict is predicted.

