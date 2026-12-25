# SURAKSHA AI — Hackathon Presentation Content

## 1. The Problem (30-Second Hook)
- Two-wheeler riders and pedestrians account for the majority of urban road fatalities in India.
- Existing roadside CCTV systems are **reactive**: they log red-light violations or review footage *after* someone is already injured.
- Unreported near-misses happen daily at dangerous intersections long before a fatal crash occurs.

## 2. Our Solution — SURAKSHA AI
- **Predict the danger. Prevent the accident. Save lives.**
- Moves from reactive monitoring to **predictive collision prevention** on low-cost CPU hardware (`~20–26 ms/frame`, ~38–50 FPS on CPU via YOLOv8n ONNX).
- **5 Core Pillars**:
  1. **Detection + Tracking**: Persistent Kalman ByteTrack IDs for motorcycles, scooters, pedestrians, bicycles, cars, buses, and trucks.
  2. **Predictive Collision Engine**: Computes Closest Point of Approach (CPA), closing velocity, stopping-distance adequacy, and VRU-prioritized risk (`LOW/MEDIUM/HIGH/CRITICAL`) — never naive proximity alone.
  3. **Near-Miss Intelligence & Black Spot Discovery**: Captures close calls that resolved without crashes, generating spatial heatmaps and clustering recurring black spots before fatalities occur.
  4. **Explainable AI + Smart Warnings**: Tells operators *why* an alert fired alongside audio/visual traffic-light warnings and optional ESP32 roadside LED/buzzer alerts.
  5. **What-If Counterfactual Simulator**: Lets traffic engineers test speed calming, early warning lead times, and crossing timing adjustments on real recorded near-misses.

