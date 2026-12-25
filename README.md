<div align="center">
  <img src="docs/logo.png" alt="Suraksha AI Logo" width="88" height="88" />
  <h1>SURAKSHA AI</h1>
  <p><strong>AI-Powered Predictive Road Safety &amp; Collision Prevention Platform</strong></p>
  <p>Predict the danger. Prevent the accident. Save lives.</p>
</div>

---

SURAKSHA AI shifts urban road safety from reactive violation logging to **real-time predictive collision prevention** focused on protecting vulnerable road users (**two-wheeler riders, pedestrians, and cyclists**). It runs **offline on standard CPUs** via `YOLOv8n` ONNX Runtime, forecasts intersecting trajectories, logs near-miss incidents, discovers road black spots, and simulates counterfactual safety interventions.

## Core Capabilities

- **CPU-Compatible Road User Detection (`backend/app/ai/detector.py`)**: Pretrained `YOLOv8n` ONNX Runtime (`CPUExecutionProvider`) detecting `person`, `bicycle`, `car`, `motorcycle`/`scooter`, `bus`, and `truck`.
- **Two-Stage Kalman Multi-Object Tracking (`backend/app/ai/tracker.py`)**: `KalmanByteTracker` with a 6-DOF constant-velocity Kalman state `[cx, cy, w, h, vx, vy]` and Hungarian IoU + center-proximity assignment for persistent track IDs.
- **Predictive Collision Intelligence Engine (`backend/app/ai/collision_engine.py`)**:
  - Rolls out 2.5s damped trajectories with growing positional uncertainty.
  - Computes Closest Point of Approach ($t_{\text{CPA}}, d_{\text{CPA}}$), closing velocity, stopping-distance deficit, and VRU priority weighting.
  - Explicitly suppresses parallel same-direction false alarms and co-moving rider-on-motorcycle self-pairs.
  - Transparently flags calibrated metric TTC (`ttc_is_calibrated = true`) vs. uncalibrated pixel-kinematic proxy (`ttc_is_calibrated = false`).
  - Produces structured **Explainable AI reasons** and factor decompositions for every alert (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`).
- **Near-Miss Intelligence & Black Spot Discovery (`backend/app/ai/near_miss.py`)**: Tracks high-risk episode lifecycles that resolve without sustained impact, classifies conflict types (`pedestrian_conflict`, `two_wheeler_cut_in`, `unsafe_overtaking`, `head_on_encroachment`, `intersection_cross_path`), generates `12x8` spatial heatmaps, and clusters recurring geo black spots.
- **Counterfactual What-If Studio (`backend/app/ai/simulator.py`)**: Re-simulates real recorded near-miss geometries under speed scaling, early warning braking lead time, evasive steering ($\Delta\theta$), and pedestrian crossing timing offsets—explicitly labeled as model-based estimates.
- **Smart Warnings & Privacy-First Edge Operation**:
  - Synthesized Web Audio multi-level tones (`frontend/src/utils/sound.ts`), traffic-light severity bar, and optional ESP32 HTTP webhook bridge (`backend/app/services/hardware_bridge.py`).
  - Toggleable Gaussian face/head & license-plate band redaction (`backend/app/ai/privacy.py`) and zero raw upload retention by default.

## 8-Page Enterprise Application (`frontend/src/`)

| Route | Module | Key Capabilities |
|---|---|---|
| `/` | **Overview** | Full-bleed dark editorial hero, live telemetry bar, interactive *Appearances* environment switcher, monitored corridor nodes, recent sessions |
| `/command-centre` | **Command Centre** | Sample clips, video upload (`.mp4/.avi/.mov/.mkv/.webm`), live webcam WebSocket (`/api/video/ws/live`), privacy blur toggle, scrubber (`Space` / `←` / `→`), timeline & diagnostics |
| `/collision-intelligence` | **Trajectory Intel** | Interactive 2.5s trajectory & uncertainty cone SVG plot, tracked actor velocities, pairwise explainable risk breakdown |
| `/near-miss-analytics` | **Near-Miss Ledger** | Severity & VRU filters, `12x8` conflict heatmap, interaction classification chart, case dossier & operator acknowledgment |
| `/simulator` | **What-If Studio** | Live recorded near-miss presets, intervention sliders, baseline vs. simulated trajectory comparison & risk reduction % |
| `/safety-map` | **Corridor Map** | Interactive Leaflet dark map, camera nodes, incident markers, clustered black spot priority queue |
| `/authority` | **Authority Reports** | Class distribution, temporal trends, corridor Smart Safety Scores, counterfactual engineering recommendations, advisory emergency summary |
| `/settings` | **System Config** | Detection/near-miss thresholds, camera calibration toggles (`px/m`), privacy controls, ESP32 bridge tester, measured benchmark report |

> **Shortcut:** Press `⌘K` / `Ctrl+K` anywhere to open the Quick Jump command palette, or switch RBAC roles (`Authority`, `Operator`, `Viewer`) in the top bar.

## Measured Evaluation Benchmarks

Measured locally on CPU (`CPUExecutionProvider`, `YOLOv8n-ONNX-CPU`) via `scripts/evaluate_pipeline.py` (see [`docs/EVALUATION_REPORT.md`](docs/EVALUATION_REPORT.md) and [`docs/evaluation_report.json`](docs/evaluation_report.json)):

- **Controlled Detection Clip** (`motorcycle_pedestrian_nearmiss.mp4`, 45 frames): **Precision 0.8200**, **Recall 0.9111** (82 TP, 18 FP, 8 FN).
- **CPU Inference Speed**: **18.49 – 30.31 ms/frame** (**33 – 54 FPS on CPU**) across controlled clips and public street footage (`person_bicycle_car.mp4`, `vtest.avi`).
- **False-Positive Baseline** (`safe_parallel_traffic.mp4`): **5.0/100 (`LOW`)**, **0 near-misses** logged.
- **Automated Tests**: `11 / 11` backend `pytest` unit & E2E API tests passing; `tsc -b && vite build` passing with `0` errors.

## Project Structure

```text
.
├── backend/
│   ├── app/
│   │   ├── ai/            # detector.py, tracker.py, collision_engine.py, near_miss.py, simulator.py, privacy.py, pipeline.py
│   │   ├── routers/       # auth.py, cameras.py, detection.py, incidents.py, simulator.py, analytics.py, settings.py
│   │   ├── services/      # analytics.py, hardware_bridge.py, seed.py
│   │   ├── config.py, database.py, main.py, models.py, schemas.py, auth.py
│   ├── models/yolov8n.onnx
│   ├── tests/             # pytest unit & integration suite
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── public/            # logo.png + images/ (hero-junction.jpg, scene-crosswalk.jpg, scene-corridor.jpg, edge-hardware.jpg)
│   ├── src/
│   │   ├── components/    # Layout.tsx, StatCard.tsx, RiskTrafficLight.tsx, ExplainableAlertCard.tsx, TrajectoryCanvas.tsx, ui/
│   │   ├── pages/         # 8 application views
│   │   ├── context/, services/, types/, utils/
│   ├── Dockerfile
│   └── package.json
├── data/samples/          # Sample demo MP4 scenarios & public verification footage
├── scripts/               # generate_demo_videos.py, evaluate_pipeline.py
├── docs/                  # Architecture, AI/ML pipeline, Datasets, API, DB Schema, Design System, Evaluation, Pitch & Roadmap
├── .env.example
├── .gitignore
└── docker-compose.yml
```

## Quick Start

### 1. Environment Configuration (Optional)
```bash
cp .env.example .env
```
By default, SURAKSHA AI runs zero-config offline with local SQLite (`suraksha_ai.db`). Set `DATABASE_URL` for PostgreSQL or `ESP32_ENABLED=true` + `ESP32_WEBHOOK_URL` for hardware alert integration.

### 2. Backend Setup
```bash
pip install -r backend/requirements.txt
python -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```
Interactive OpenAPI docs: `http://127.0.0.1:8000/docs`

### 3. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
Open `http://127.0.0.1:5173/` (or `http://localhost:5173/`).

### 4. Tests, Build & Benchmarks
```bash
python -m pytest backend/tests -v
python scripts/evaluate_pipeline.py
cd frontend && npm run build
```

### 5. Docker Deployment
```bash
docker compose up --build
```

## Documentation Index

- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — System & sequence diagrams
- [`docs/AI_ML_PIPELINE.md`](docs/AI_ML_PIPELINE.md) — Detection, Kalman tracking, CPA collision risk & near-miss math
- [`docs/DATASET_AND_MODELS.md`](docs/DATASET_AND_MODELS.md) — BDD100K, KITTI, JAAD, PIE, COCO & ONNX model rationale
- [`docs/API_DOCUMENTATION.md`](docs/API_DOCUMENTATION.md) — REST & WebSocket contract reference
- [`docs/DATABASE_SCHEMA.md`](docs/DATABASE_SCHEMA.md) — Relational schema & ER diagram
- [`docs/DESIGN.md`](docs/DESIGN.md) — Enterprise design tokens, typography & WCAG 2.1 AA/AAA matrix
- [`docs/EVALUATION_REPORT.md`](docs/EVALUATION_REPORT.md) — Measured latency, detection & false-positive analysis
- [`docs/DEMO_SCENARIOS.md`](docs/DEMO_SCENARIOS.md) — Step-by-step live demo walkthroughs
- [`docs/HACKATHON_PITCH.md`](docs/HACKATHON_PITCH.md) & [`docs/SCALABILITY_ROADMAP.md`](docs/SCALABILITY_ROADMAP.md)
