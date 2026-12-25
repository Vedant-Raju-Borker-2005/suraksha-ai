# Dataset & Model Evaluation Notes

## Public Traffic & VRU Datasets Evaluated

| Dataset | Focus | Relevance to SURAKSHA AI | License / Constraints |
|---|---|---|---|
| **BDD100K** | Diverse urban driving (cars, riders, pedestrians, day/night) | Strong vehicle + pedestrian detection benchmark | Research/non-commercial terms |
| **KITTI** | Calibrated stereo/depth + 3D vehicle & pedestrian tracking | Useful for validating metric TTC & stopping distance when calibrated | CC BY-NC-SA 3.0 |
| **JAAD** | Joint Attention in Autonomous Driving (pedestrian crossing intention) | Directly models pedestrian crossing behavior & VRU risk | Research academic license |
| **PIE** | Pedestrian Intention Estimation with ego-speed & bounding boxes | Benchmarks trajectory prediction & crossing timing | Research academic license |
| **COCO (80-class)** | Pretrained general object detection (`person`, `bicycle`, `car`, `motorcycle`, `bus`, `truck`) | Covers all required road-user classes out-of-the-box | CC BY 4.0 annotations |

## Selected Pretrained Model

- **Model**: `YOLOv8n` exported to ONNX (`backend/models/yolov8n.onnx`, 12.8 MB, FP32)
- **Runtime**: `onnxruntime` (`CPUExecutionProvider`) — zero GPU requirement, offline-ready, deterministic CPU execution.
- **Why YOLOv8n ONNX**:
  1. Small footprint (12.8 MB) suitable for edge deployment.
  2. Native COCO coverage of `person`, `bicycle`, `car`, `motorcycle`, `bus`, and `truck`.
  3. Clean ONNX graph avoiding heavy runtime framework overhead.
  4. Licensing note: Ultralytics YOLOv8 weights carry AGPL-3.0 (commercial deployments can swap to Apache-2.0 YOLO/RT-DETR ONNX via the `BaseDetector` interface without rewriting any application code).

## Important Honesty & Calibration Caveats

- Monocular uncalibrated CCTV video cannot directly measure exact physical meters or km/h without camera calibration (`pixels_per_meter` or homography).
- SURAKSHA AI explicitly flags `ttc_is_calibrated` on every prediction and incident.
- Detection & tracking metrics in `docs/evaluation_report.json` are measured strictly on local test footage (`data/samples/`) and should not be extrapolated as general Indian road mAP without field fine-tuning on local Indian traffic datasets (e.g., IDD — India Driving Dataset).

