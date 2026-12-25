# SURAKSHA AI — AI/ML Pipeline Documentation

## 1. Modular Stages

1. **Detection (`backend/app/ai/detector.py`)**:
   - Implements `BaseDetector` abstraction so detectors can be swapped cleanly.
   - Uses `YOLOOnnxDetector` backed by `onnxruntime` (`CPUExecutionProvider`) with `yolov8n.onnx` (640×640 letterboxed RGB input).
   - Filters COCO classes specifically for road safety: `person` (0), `bicycle` (1), `car` (2), `motorcycle` (3, with compact aspect-ratio `scooter` sub-labeling), `bus` (5), `truck` (7).
   - Runs class-aware OpenCV NMS (`cv2.dnn.NMSBoxes`) and un-letterboxes coordinates back to native video resolution.

2. **Privacy Filter (`backend/app/ai/privacy.py`)**:
   - Optional pre-display redaction applying Gaussian blur to pedestrian/rider upper-head regions, Haar-cascade detected faces, and motorized vehicle bumper/license-plate bands.

3. **Multi-Object Tracking (`backend/app/ai/tracker.py`)**:
   - Two-stage ByteTrack-inspired `KalmanByteTracker` using a 6-state constant-velocity Kalman Filter `[cx, cy, w, h, vx, vy]`.
   - Stage 1 associates high-confidence detections (`>= 0.42`) via Hungarian assignment (`scipy.optimize.linear_sum_assignment`) combining IoU and normalized center proximity.
   - Stage 2 recovers low-confidence detections (`0.20..0.42`) against remaining tracks, maintaining persistent IDs across brief occlusions or blur.

4. **Predictive Collision Intelligence (`backend/app/ai/collision_engine.py`)**:
   - **Trajectory Rollout**: Projects damped constant-velocity paths over $T = 2.5\text{ s}$ with growing positional uncertainty radii derived from Kalman state covariance `P` and speed.
   - **Closest Point of Approach (CPA)**: Computes $t_{\text{CPA}} = \operatorname{clip}(-\frac{\Delta \mathbf{p} \cdot \Delta \mathbf{v}}{\|\Delta \mathbf{v}\|^2}, 0, T)$ and separation $d_{\text{CPA}}$.
   - **Anti-Proximity-Only Guard**: Parallel same-direction traffic with low closing velocity ($v_{\text{close}} < 18\text{ px/s}$, $|\Delta \theta| < 22^\circ$) and diverging pairs are explicitly kept `LOW`.
   - **Calibration Honesty**: When `pixels_per_meter` is configured on a camera (`is_calibrated=True`), TTC and stopping distance ($v t_r + v^2 / 2a$) are reported as calibrated metric estimates; otherwise, they are explicitly marked `ttc_is_calibrated = False` (pixel-kinematic proxy).
   - **VRU Priority Weighting**: Pedestrian/cyclist/two-wheeler interactions receive explicit priority weighting.
   - **Explainable AI**: Outputs decomposed `factor_breakdown` and plain-English reasons for every alert.

5. **Near-Miss Lifecycle & Black Spots (`backend/app/ai/near_miss.py`)**:
   - Opens an episode when risk $\ge$ threshold (default 60.0) for $\ge 2$ consecutive frames, and emits a persistent `NearMissIncident` when the conflict clears without collision or the stream ends.
   - Classifies interaction type (`pedestrian_conflict`, `two_wheeler_cut_in`, `unsafe_overtaking`, `head_on_encroachment`, `intersection_cross_path`).
   - Clusters incident coordinates via `discover_black_spots()` to surface recurring high-risk corridors.

6. **What-If Simulator (`backend/app/ai/simulator.py`)**:
   - Applies speed scaling, early warning braking lead time, heading delta ($\Delta\theta$), and pedestrian timing offset to baseline actor states and runs the exact `CollisionEngine.evaluate_pair()` logic to compare before/after risk.

