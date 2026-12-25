# SURAKSHA AI — System Architecture

## High-Level Architecture

```mermaid
flowchart LR
  subgraph Sources["Video & Sensor Inputs"]
    UP["Uploaded Video (.mp4/.avi)"]
    DEMO["Sample Demo Clips (data/samples)"]
    CAM["Live Webcam (WebRTC -> JPEG WS)"]
  end

  subgraph EdgeAI["Offline CPU AI Pipeline (Python / FastAPI)"]
    DET["YOLOv8n ONNX Runtime Detector"]
    PRIV["Privacy Redaction Filter (Face/Plate Blur)"]
    TRK["Kalman + IoU ByteTrack Tracker"]
    COLL["Predictive Collision Engine (CPA / TTC / VRU Priority)"]
    NM["Near-Miss Lifecycle Detector & Black Spot Clusterer"]
    SIM["What-If Counterfactual Simulator"]
  end

  subgraph Persistence["Storage & Bridges"]
    DB[("SQLite / PostgreSQL via SQLAlchemy")]
    ESP["Optional ESP32 Alert Bridge (LED/Buzzer Webhook)"]
  end

  subgraph UI["React + TypeScript Command-Centre UI"]
    CC["Command Centre & Live Warnings"]
    CI["Collision Intelligence & Trajectories"]
    NMA["Near-Miss Analytics & Heatmaps"]
    WIF["What-If Simulator"]
    MAP["Road Safety Map (Leaflet)"]
    AUTH["Authority Dashboard & Recommendations"]
  end

  UP --> DET
  DEMO --> DET
  CAM --> DET
  DET --> TRK
  TRK --> PRIV
  TRK --> COLL
  COLL --> NM
  NM --> DB
  COLL --> SIM
  COLL --> ESP
  DB --> UI
  SIM --> WIF
  COLL --> CC
  COLL --> CI
  NM --> NMA
  NM --> MAP
  DB --> AUTH
```

## Real-Time Predictive Flow

```mermaid
sequenceDiagram
  participant User as Operator / Browser
  participant API as FastAPI Backend
  participant AI as YOLOv8n + Kalman + CollisionEngine
  participant DB as SQLAlchemy DB

  User->>API: POST /api/video/upload or WS /api/video/ws/live
  loop Every Sampled Frame
    API->>AI: process_frame(frame, dt, camera_calibration)
    AI->>AI: Detect road users (ONNX CPU) + Kalman ByteTrack IDs
    AI->>AI: Roll out 2.5s trajectories & compute CPA / TTC / Risk Score
    AI-->>API: FrameAnalysis + Explainable Reasons + NearMissEvents
  end
  API->>DB: Persist VideoSession & NearMissIncident rows
  API-->>User: Annotated frames + Risk Timeline + Alerts (Audio/Visual)
```

