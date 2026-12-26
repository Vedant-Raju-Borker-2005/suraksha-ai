<div align="center">
  <img src="docs/logo.png" alt="Suraksha AI Logo" width="88" height="88" />
  <h1>SURAKSHA AI</h1>
</div>
---

# SURAKSHA AI --- AI-Powered Predictive Road Safety & Collision Prevention Platform

**Team Name:** Garuda Coders\
**Team Members:** Abhishek, Karthik, Sahir, Vedant\
**Project Theme:** Protecting two-wheeler riders and pedestrians\
**Tagline:** Predict the Danger. Prevent the Accident. Save Lives.

**GitHub Repository:**
https://github.com/Vedant-Raju-Borker-2005/suraksha-ai

------------------------------------------------------------------------

## 1. Theme and Problem

### Theme

SURAKSHA AI addresses the road-safety challenge **"Protecting
two-wheeler riders and pedestrians."**

### Problem

Two-wheeler riders and pedestrians are vulnerable road users who face
serious risks when vehicles, people and road conditions create dangerous
interactions. Conventional road monitoring is often reactive: a
dangerous situation may be noticed only after a collision or through
manual observation. SURAKSHA AI analyses video, tracks road users and
estimates potentially unsafe interactions so that operators can review
risk events and locations that may need road-safety attention.

### Target road users and environments

-   Two-wheeler riders and pedestrians.
-   Other road users whose movement may create a conflict, including
    bicycles, cars, buses and trucks.
-   Intended environments include busy junctions, pedestrian crossings,
    mixed-traffic roads and locations selected for road-safety
    monitoring.
-   **Field pilot status:** The repository documents sample-video
    demonstrations and public-footage tests. It does not establish that
    a live field pilot has been conducted at a real road location. The
    demo scenario labels one sample camera as `CAM-BLR-01` ("Silk Board
    Junction North"); this is a demonstration preset, not evidence of an
    installed pilot camera.

## 2. Solution Overview

SURAKSHA AI is an AI-assisted road-safety monitoring platform. It
processes uploaded/sample traffic videos and live webcam frames, detects
road users, tracks their movement, estimates potential trajectory
conflicts and displays explainable risk alerts. It also records
near-miss episodes, visualises recurring risk locations and provides a
what-if simulator for comparing modelled interventions.

### Intended users

-   Traffic and road-safety authorities.
-   Road infrastructure planners.
-   Organisations responsible for monitoring high-risk road locations.
-   Operators reviewing traffic-camera footage.

### Implemented capabilities in the repository

  --------------------------------------------------------------------------
  Capability              Repository status       Implementation
  ----------------------- ----------------------- --------------------------
  Road-user detection     **Implemented**         Pretrained YOLOv8n
                                                  exported to ONNX; ONNX
                                                  Runtime CPU execution.
                                                  Detects person, bicycle,
                                                  car, motorcycle/scooter,
                                                  bus and truck.

  Multi-object tracking   **Implemented**         Two-stage
                                                  ByteTrack-inspired
                                                  `KalmanByteTracker`,
                                                  Kalman state and Hungarian
                                                  assignment using IoU and
                                                  centre proximity.

  Movement / trajectory   **Implemented**         Short-horizon damped
  analysis                                        trajectory projection with
                                                  uncertainty estimates.

  Collision-risk          **Implemented**         Closest Point of Approach
  estimation and alerts                           (CPA), closing velocity,
                                                  stopping-distance deficit,
                                                  vulnerable-road-user
                                                  weighting and explainable
                                                  LOW/MEDIUM/HIGH/CRITICAL
                                                  risk levels.

  Near-miss event logging **Implemented**         Near-miss lifecycle
  and risk visualisation                          handling, interaction
                                                  classification, spatial
                                                  heatmap and recurring
                                                  black-spot clustering.

  What-if risk simulation **Implemented**         Re-simulates recorded
                                                  near-miss geometries with
                                                  speed scaling, early
                                                  braking lead time, heading
                                                  change and pedestrian
                                                  crossing-time offset.
                                                  Results are model-based
                                                  estimates.

  Privacy redaction       **Implemented as an     Toggleable Gaussian blur
                          optional control**      for face/head regions and
                                                  licence-plate bands. It is
                                                  not enabled by default in
                                                  the documented
                                                  configuration.

  ESP32 alert bridge      **Optional              HTTP webhook bridge for an
                          integration**           external LED/buzzer
                                                  device; requires
                                                  compatible hardware and
                                                  configuration and is not
                                                  required for the software
                                                  demo.
  --------------------------------------------------------------------------


## 3. How It Works

### Processing pipeline

1.  **Input:** The operator selects a sample clip, uploads a supported
    video (`.mp4`, `.avi`, `.mov`, `.mkv`, `.webm`) or connects a live
    webcam through the WebSocket interface.
2.  **Detection:** The FastAPI backend processes sampled frames with the
    YOLOv8n ONNX model using ONNX Runtime's `CPUExecutionProvider`.
3.  **Privacy filtering:** Optional face/head and licence-plate-band
    redaction can be applied to the displayed/processed imagery.
4.  **Tracking:** A two-stage Kalman/ByteTrack-inspired tracker
    associates detections across frames and maintains track IDs through
    brief occlusions.
5.  **Risk analysis:** The collision engine projects damped trajectories
    over a 2.5-second horizon and evaluates Closest Point of Approach,
    closing velocity, stopping-distance deficit and vulnerable-road-user
    priority. It suppresses selected proximity-only false alarms,
    including parallel same-direction traffic and rider/motorcycle
    self-pairs.
6.  **Explainable alerts:** The interface presents LOW, MEDIUM, HIGH or
    CRITICAL risk, together with factor breakdowns and plain-language
    reasons. Browser audio and visual traffic-light warnings are
    supported.
7.  **Near-miss events:** High-risk episodes are tracked and, when the
    conflict resolves without sustained impact or the stream ends, saved
    as near-miss incidents with interaction categories.
8.  **Analytics:** Incident data is used by the near-miss dashboard,
    spatial heatmap, safety map and authority reports to help identify
    recurring risk locations.
9.  **What-if analysis:** An operator can adjust speed, early-warning
    braking lead time, heading and pedestrian crossing timing and
    compare the modelled risk with the baseline event.

### Architecture / technology

  -----------------------------------------------------------------------
  Component                           Technology actually used
  ----------------------------------- -----------------------------------
  Frontend / dashboard                React 18, TypeScript, Vite, React
                                      Router, Tailwind CSS, Recharts,
                                      Leaflet / React-Leaflet, Framer
                                      Motion and Lucide React.

  Backend / API                       Python, FastAPI, Uvicorn, Pydantic
                                      and SQLAlchemy; REST endpoints and
                                      WebSocket video interface.

  Detection model                     Pretrained YOLOv8n, exported to
                                      ONNX
                                      (`backend/models/yolov8n.onnx`),
                                      FP32, 640×640 input; approximately
                                      12.8 MB as documented in the
                                      repository.

  Inference runtime                   ONNX Runtime with
                                      `CPUExecutionProvider`; no GPU is
                                      required for the documented
                                      inference path.

  Tracking method                     Two-stage ByteTrack-inspired Kalman
                                      tracker (`KalmanByteTracker`) with
                                      Hungarian assignment using IoU and
                                      normalized centre proximity.

  Risk-analysis method                2.5-second damped trajectory
                                      rollout, uncertainty growth,
                                      Closest Point of Approach, closing
                                      velocity, stopping-distance
                                      deficit, VRU priority weighting and
                                      explainable factor breakdown.

  Storage                             SQLite by default through
                                      SQLAlchemy; PostgreSQL can be
                                      configured using `DATABASE_URL`.

  Hardware / camera                   Sample videos, uploaded video and
                                      live webcam input are supported.
                                      Optional ESP32 HTTP webhook bridge
                                      for an external LED/buzzer.
                                      Dedicated ESP32 hardware is not
                                      required for the software PoC.
  -----------------------------------------------------------------------

## 4. Setup and Run

### Prerequisites

-   Windows, macOS or Linux.
-   Git.
-   Python 3 and `pip`.
-   Node.js and `npm` for the frontend.
-   No CUDA-capable GPU is required; the model runs through ONNX Runtime
    CPU execution.
-   A webcam is optional. Sample video files are included under
    `data/samples/`.

### Installation --- Windows Command Prompt

``` cmd
git clone https://github.com/Vedant-Raju-Borker-2005/suraksha-ai.git
cd suraksha-ai

python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r backend\requirements.txt
```

### Optional environment configuration

The application runs locally with SQLite by default. If environment
overrides are needed, copy the example file:

``` cmd
copy .env.example .env
```

Review `.env.example` before changing configuration. `DATABASE_URL` can
be set for PostgreSQL. The optional hardware bridge uses `ESP32_ENABLED`
and `ESP32_WEBHOOK_URL`. Do not commit secrets or production
credentials. The development `SECRET_KEY` in the source configuration
must be replaced before any non-local deployment.

### Run the backend

From the repository root, with the virtual environment activated:

``` cmd
python -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```

-   Backend base URL: `http://127.0.0.1:8000`
-   Interactive API documentation: `http://127.0.0.1:8000/docs`

### Run the frontend

Open a second Command Prompt window:

``` cmd
cd suraksha-ai\frontend
npm install
npm run dev
```

Open `http://localhost:5173/` (or the local URL printed by Vite).

### Tests, build and evaluation

From the repository root, with the backend environment activated:

``` cmd
python -m pytest backend\tests -v
python scripts\evaluate_pipeline.py
```

For the frontend production build, open a Command Prompt in `frontend`:

``` cmd
npm run build
```

### Docker

If Docker Desktop and Docker Compose are installed:

``` cmd
docker compose up --build
```

### Demo input

Sample video scenarios are stored in `data/samples/`. The evaluation
report names these clips:

-   `motorcycle_pedestrian_nearmiss.mp4`
-   `two_wheeler_cut_in.mp4`
-   `safe_parallel_traffic.mp4`
-   `person_bicycle_car.mp4`
-   `vtest.avi`

The Command Centre is available at `/command-centre` after opening the
frontend. The documented live webcam endpoint is `/api/video/ws/live`.

## 5. Data or Components

### Data and model

  -----------------------------------------------------------------------
  Item                                Details
  ----------------------------------- -----------------------------------
  Detection model                     YOLOv8n pretrained model exported
                                      to ONNX
                                      (`backend/models/yolov8n.onnx`).

  Model format / size                 ONNX, FP32, approximately 12.8 MB;
                                      640×640 letterboxed RGB input.

  Model classes used                  COCO class IDs: person (0), bicycle
                                      (1), car (2), motorcycle (3), bus
                                      (5), truck (7). Motorcycle
                                      detections may receive a scooter
                                      sub-label based on aspect ratio.

  Runtime                             `onnxruntime` with
                                      `CPUExecutionProvider`; offline CPU
                                      inference.

  Sample data                         Demo videos in `data/samples/`,
                                      including controlled
                                      near-miss/cut-in/safe-traffic
                                      scenarios and public verification
                                      footage.

  Public footage named in evaluation  `person_bicycle_car.mp4`
                                      (identified in the evaluation
                                      report as Intel IoT public footage)
                                      and `vtest.avi` (identified as
                                      OpenCV public footage).

  Other datasets discussed in project BDD100K, KITTI, JAAD, PIE and COCO
  documentation                       are described as relevant public
                                      datasets/benchmarks.

  Data preparation                    Frames are resized/letterboxed to
                                      the model's 640×640 input,
                                      detections are filtered to
                                      road-user classes, class-aware
                                      OpenCV NMS is applied and boxes are
                                      mapped back to source-frame
                                      coordinates.

  Privacy handling                    Optional Gaussian blur for
                                      face/head and licence-plate bands.
                                      Raw uploads are not retained by
                                      default in the documented settings;
                                      review deployment settings and
                                      applicable privacy obligations
                                      before using real CCTV footage.
  -----------------------------------------------------------------------

### Software and hardware components

  -------------------------------------------------------
  Component       Model /                      Quantity 
                  specification                         
  --------------- ---------------- ----------------------
  Computer        Existing                            1  
                  laptop/desktop                        
                  capable of                            
                  running Python                        
                  and Node.js; CPU                      
                  inference                             
                  supported                             

  Camera / video  Existing webcam                     1
  source          or supplied                          
                  sample video                          

  Optional alert  ESP32 with        0 for software-only
  hardware        LED/buzzer and                   demo
                  network access,                       
                  if the optional                       
                  webhook bridge                        
                  is demonstrated                       

  **Software PoC  Uses an existing                  ---
  total**         computer and                          
                  sample                                
                  footage/webcam                        
  -------------------------------------------------------

## 6. Results

The figures below are reproduced from `docs/EVALUATION_REPORT.md` and
the repository's evaluation script. They are local prototype
measurements, not independently certified road-deployment results.

### Automated tests and build

  --------------------------------------------------------------------------------------------
  Test              Conditions                             Result            Status
  ----------------- -------------------------------------- ----------------- -----------------
  Backend automated `python -m pytest backend/tests -v`;   **11 / 11         **PASS**
  tests             collision engine, tracker, near-miss,  passed** in the   
                    simulator and API tests                documented run    
                                                           (4.99 seconds)    

  Frontend          `cd frontend && npm run build`         **0               **PASS**
  production build  (`tsc -b && vite build`)               TypeScript/Vite   
                                                           errors**          
  --------------------------------------------------------------------------------------------

### Detection benchmark

  ----------------------------------------------------------------------------------------------------------
  Test              Input / conditions                                   Measured result   Status
  ----------------- ---------------------------------------------------- ----------------- -----------------
  Detection and     `data/samples/motorcycle_pedestrian_nearmiss.mp4`,   82 true           **Measured on
  tracking          first 45 frames, 90 expected actor instances         positives, 18     controlled demo
                                                                         false positives,  footage**
                                                                         8 false           
                                                                         negatives;        
                                                                         precision         
                                                                         **0.8200**,       
                                                                         recall **0.9111** 

  ----------------------------------------------------------------------------------------------------------

### End-to-end CPU benchmarks

  ------------------------------------------------------------------------------------------------------------------------
  Video                                  Type            Frames      Mean       P95   Effective Peak risk      Near-misses
                                                                  latency   latency     CPU FPS                     logged
  -------------------------------------- ------------ --------- --------- --------- ----------- ------------ -------------
  `motorcycle_pedestrian_nearmiss.mp4`   Controlled          60  30.31 ms  42.79 ms       32.99 100.0                    3
                                         demo                                                   (CRITICAL)   

  `two_wheeler_cut_in.mp4`               Controlled          60  20.52 ms  29.62 ms       48.73 94.3                     3
                                         demo                                                   (CRITICAL)   

  `safe_parallel_traffic.mp4`            Controlled          60  19.32 ms  22.82 ms       51.75 5.0 (LOW)                0
                                         baseline                                                            

  `person_bicycle_car.mp4`               Public              35  18.49 ms  23.40 ms       54.07 0.0 (LOW)                0
                                         footage                                                             
                                         (Intel IoT)                                                         

  `vtest.avi`                            Public              35  21.98 ms  31.87 ms       45.50 94.3                     6
                                         footage                                                (CRITICAL)   
                                         (OpenCV)                                                            
  ------------------------------------------------------------------------------------------------------------------------

### Observed results and limitations

-   The safe parallel-traffic baseline remained LOW at 5.0/100 and
    logged zero false near-misses in the documented test.
-   The controlled motorcycle/pedestrian and two-wheeler cut-in clips
    triggered HIGH/CRITICAL risk episodes and near-miss records.
-   Heavy occlusion (reported as greater than 65% bounding-box overlap)
    can temporarily reduce single-frame recall. The tracker uses
    two-stage association and Kalman coasting (`max_missed_frames=12`)
    to mitigate brief losses.
-   Uncalibrated monocular footage cannot provide physical metres or
    km/h. The application flags uncalibrated TTC as a pixel-kinematic
    proxy.
-   The test set is limited. Results should not be extrapolated to all
    Indian roads, weather, lighting, camera placements or traffic
    conditions. Field validation and local dataset evaluation are still
    required.
-   What-if risk reduction is a simulation estimate, not proof that an
    intervention will prevent a real collision.

## 7. Demo and Pitch Links

-   **Source-code repository:**
    https://github.com/Vedant-Raju-Borker-2005/suraksha-ai
-   **Demo video:**
    https://drive.google.com/file/d/1ZxmVK_0hzoWPpaQkD0ycPKV0tqWExcvO/view?usp=sharing
-   **Pitch deck:**
    https://docs.google.com/presentation/d/10b9gCpcYDkhpRAlXsOhbV9qEofx_bQ2x/edit?usp=sharing&ouid=117098498540312157250&rtpof=true&sd=true
-   **Idea submission document:**
    https://drive.google.com/file/d/1gFdYq6GLBzJZ1kdGDsOHUeJ1JRt0j77J/view?usp=drive_link

## 8. Team

**Team Name: Garuda Coders**


  -----------------------------------------------------------------------
  Team member             Work allocation         Responsibilities /
                                                  deliverables
  ----------------------- ----------------------- -----------------------
  **Abhishek**            Video input,            Prepare permitted
                          sample-data preparation sample inputs; own the
                          and detection pipeline  video-input workflow
                                                  and road-user detection
                                                  integration; document
                                                  model source, classes
                                                  and limitations; run
                                                  detection tests on
                                                  agreed clips.

  **Karthik**             Object tracking and     Own the
                          movement analysis       Kalman/ByteTrack
                                                  tracking workflow;
                                                  maintain track
                                                  identities and movement
                                                  estimates; test
                                                  tracking across scenes
                                                  and occlusions;
                                                  document assumptions
                                                  and failure cases.

  **Sahir**               Collision-risk logic,   Own risk-estimation and
                          alerts and event        explainability logic;
                          handling                validate alert levels
                                                  and factors; test
                                                  near-miss
                                                  lifecycle/event
                                                  handling and what-if
                                                  outputs; document that
                                                  risk estimates are not
                                                  guaranteed collision
                                                  predictions.

  **Vedant**              Frontend/dashboard,     Own dashboard
                          backend integration and integration and API
                          demo packaging          connections; integrate
                                                  alert/event
                                                  visualisations; verify
                                                  local setup and build;
                                                  package the PoC and
                                                  coordinate demo
                                                  readiness.
  -----------------------------------------------------------------------

### Shared responsibilities

-   All four members participate in system design, integration, testing,
    debugging and final presentation.
-   Each member reviews another member's work and helps resolve
    integration issues.
-   All members contribute to README review, evidence collection, demo
    rehearsal and final submission.

------------------------------------------------------------------------
