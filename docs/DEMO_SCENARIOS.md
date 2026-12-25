# SURAKSHA AI — Live Demonstration Scenarios

All demo scenarios execute **real frame-by-frame YOLOv8n ONNX inference, Kalman ByteTracking, and Predictive Collision Engine scoring** on MP4 video files stored in `data/samples/`. They are clearly tagged `is_demo = true` in the database and UI.

## Scenario 1: Motorcycle & Crossing Pedestrian Near-Miss (`motorcycle_pedestrian_nearmiss.mp4`)
1. Open **Command Centre** (`/command-centre`).
2. Select camera `CAM-BLR-01` (Silk Board Junction North, calibrated at `22.0 px/m`).
3. Click **Motorcycle & Crossing Pedestrian Near-Miss**.
4. **Observed Behavior**:
   - YOLOv8n detects `motorcycle` and `person` with persistent track IDs.
   - Predicted 2.5s trajectories converge on the zebra crosswalk.
   - Risk score rises dynamically into `HIGH` / `CRITICAL` with Traffic-Light warning and Web Audio alert.
   - Explainable reasons detail VRU priority, closing speed, and insufficient stopping margin.
   - A near-miss incident (`NM-...`) is saved automatically to SQLite and updates the **Near-Miss Analytics**, **Road Safety Map**, and **Authority Dashboard** pages.
5. Open **What-If Simulator** (`/simulator`) and select the recorded `NM-...` preset:
   - Lower approaching speed to `60%` and set Early Warning Lead Time to `1.0s`.
   - Observe risk drop from `HIGH/CRITICAL` down to `LOW`, showing ~60–90% simulated risk reduction.

## Scenario 2: Two-Wheeler Diagonal Cut-In (`two_wheeler_cut_in.mp4`)
- Demonstrates multi-vehicle lateral merge conflict (`motorcycle` cutting across a `car` lane), triggering `two_wheeler_cut_in` classification and channelization recommendations.

## Scenario 3: Safe Parallel Traffic Baseline (`safe_parallel_traffic.mp4`)
- Demonstrates our **anti-proximity-only** intelligence: `motorcycle` and `car` travel in adjacent lanes at matching velocity (`~145 px/s`).
- Peak risk remains `LOW` (`5.0/100`) and **zero false-positive near-misses** are logged.

