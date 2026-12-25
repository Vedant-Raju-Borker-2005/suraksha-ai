# SURAKSHA AI — REST & WebSocket API Documentation

Base URL (local): `http://127.0.0.1:8000` (Interactive OpenAPI docs available at `/docs`).

## Health & Auth
- `GET /api/health` — Returns service health, ONNX model readiness, and offline CPU status.
- `POST /api/auth/token` — Issues a JWT Bearer token for `{ "username": "...", "role": "viewer" | "operator" | "authority" }`.
- `GET /api/auth/me` — Returns current user role context.

## Video Processing & Live Streaming
- `GET /api/video/demos` — Lists available sample scenarios in `data/samples/`.
- `POST /api/video/demo/{scenario_id}?camera_id=...&privacy_blur=false` — Runs real YOLOv8n ONNX + Tracker + CollisionEngine + Near-Miss pipeline on a prerecorded sample MP4.
- `POST /api/video/upload` (`multipart/form-data`: `file`, `camera_id`, `privacy_blur`) — Validates video extension/size, runs AI pipeline, deletes raw upload unless `retain_raw_uploads=true`, returns `VideoAnalysisSummaryOut`.
- `GET /api/video/sessions/{session_id}` — Retrieves stored session metrics, timeline, and key frames.
- `WS /api/video/ws/live` — Accepts JSON frames `{ "camera_id": "...", "privacy_blur": false, "image_b64": "...", "dt": 0.25 }` and streams back `FrameAnalysisOut`.

## Cameras & Calibration
- `GET /api/cameras` — List configured cameras.
- `POST /api/cameras` — Register a new camera node (requires `operator` or `authority`).
- `PATCH /api/cameras/{camera_id}` — Update status, `is_calibrated`, `pixels_per_meter`, or `fps`.

## Near-Miss Incidents & Emergency Advisory
- `GET /api/incidents?risk_level=&interaction_type=&camera_id=&vru_only=false` — Query recorded near-miss events.
- `GET /api/incidents/{incident_id}` — Retrieve full incident evidence & actor snapshot.
- `PATCH /api/incidents/{incident_id}/acknowledge` — Mark incident reviewed with operator notes.
- `GET /api/incidents/{incident_id}/emergency-summary` — Generates an advisory summary & helpline info (explicitly notes no automatic emergency dispatch).

## What-If Simulator
- `GET /api/simulator/presets` — Returns canonical scenarios plus presets generated from recently recorded real near-miss incidents.
- `POST /api/simulator/run` — Runs counterfactual kinematic simulation comparing baseline vs modified speed, early warning lead time, heading shift, and pedestrian crossing timing.

## Analytics, Heatmaps & Settings
- `GET /api/analytics/overview` — Aggregate KPIs, class distribution, hourly trends, black spots, and road-segment Smart Safety Scores.
- `GET /api/analytics/heatmap` — `12x8` normalized spatial conflict grid + geo coordinates.
- `GET /api/analytics/blackspots` — Clustered recurring black spot zones.
- `GET /api/settings` / `PUT /api/settings` — Read/update detection thresholds, privacy defaults, and optional ESP32 webhook settings.
- `POST /api/settings/hardware/test` — Test optional ESP32 LED/buzzer HTTP bridge.
- `POST /api/settings/privacy/purge-uploads` — Delete any temporary raw upload files.
- `GET /api/settings/evaluation` — Retrieve `docs/evaluation_report.json`.

