"""Modular Road User Detector supporting CPU-compatible YOLOv8 ONNX inference."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
import time
from typing import Dict, List, Optional, Tuple
import cv2
import numpy as np
import onnxruntime as ort


# COCO class IDs relevant to road safety
ROAD_USER_CLASSES: Dict[int, str] = {
    0: "person",
    1: "bicycle",
    2: "car",
    3: "motorcycle",
    5: "bus",
    7: "truck",
}

VRU_CLASSES = {"person", "bicycle", "motorcycle", "scooter"}


@dataclass
class Detection:
    bbox: Tuple[float, float, float, float]  # x1, y1, x2, y2
    confidence: float
    class_id: int
    label: str


class BaseDetector(ABC):
    """Abstract interface so detection models can be swapped without rewriting the pipeline."""

    backend_name: str = "base"

    @abstractmethod
    def detect(self, frame: np.ndarray, conf_threshold: float = 0.35) -> Tuple[List[Detection], float]:
        """Run detection on a BGR OpenCV frame and return (detections, latency_ms)."""


class YOLOOnnxDetector(BaseDetector):
    """CPU-compatible YOLOv8n/YOLO11n ONNX Runtime detector."""

    def __init__(
        self,
        model_path: str,
        input_size: int = 640,
        iou_threshold: float = 0.45,
    ) -> None:
        self.model_path = Path(model_path)
        if not self.model_path.exists():
            raise FileNotFoundError(f"ONNX model not found at: {self.model_path}")
        self.input_size = input_size
        self.iou_threshold = iou_threshold
        self.backend_name = f"YOLOv8n-ONNX-CPU ({self.model_path.name})"
        opts = ort.SessionOptions()
        opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        self.session = ort.InferenceSession(
            str(self.model_path),
            sess_options=opts,
            providers=["CPUExecutionProvider"],
        )
        self.input_name = self.session.get_inputs()[0].name

    def _preprocess(self, frame: np.ndarray) -> Tuple[np.ndarray, float, int, int]:
        h, w = frame.shape[:2]
        scale = min(self.input_size / h, self.input_size / w)
        nh, nw = int(round(h * scale)), int(round(w * scale))
        resized = cv2.resize(frame, (nw, nh), interpolation=cv2.INTER_LINEAR)
        canvas = np.full((self.input_size, self.input_size, 3), 114, dtype=np.uint8)
        dw = (self.input_size - nw) // 2
        dh = (self.input_size - nh) // 2
        canvas[dh : dh + nh, dw : dw + nw] = resized
        rgb = canvas[:, :, ::-1].transpose(2, 0, 1).astype(np.float32) / 255.0
        return np.ascontiguousarray(rgb[None, ...]), scale, dw, dh

    def _classify_two_wheeler(self, class_id: int, bbox: Tuple[float, float, float, float]) -> str:
        base_label = ROAD_USER_CLASSES[class_id]
        if class_id == 3:
            w = max(1.0, bbox[2] - bbox[0])
            h = max(1.0, bbox[3] - bbox[1])
            # Compact upright aspect ratios commonly correspond to scooters/mopeds in Indian urban traffic
            if (h / w) > 1.28 and (w * h) < 18000:
                return "scooter"
        return base_label

    def detect(self, frame: np.ndarray, conf_threshold: float = 0.35) -> Tuple[List[Detection], float]:
        if frame is None or frame.size == 0:
            return [], 0.0

        t0 = time.perf_counter()
        blob, scale, dw, dh = self._preprocess(frame)
        outputs = self.session.run(None, {self.input_name: blob})
        pred = outputs[0]

        # Standard YOLOv8 ONNX output shape: (1, 84, 8400) -> transpose to (8400, 84)
        if pred.ndim == 3:
            pred = pred[0]
        if pred.shape[0] < pred.shape[1]:
            pred = pred.T

        boxes_xywh = pred[:, :4]
        class_scores = pred[:, 4:]

        target_ids = list(ROAD_USER_CLASSES.keys())
        target_scores = class_scores[:, target_ids]
        best_idx_in_target = np.argmax(target_scores, axis=1)
        best_scores = target_scores[np.arange(target_scores.shape[0]), best_idx_in_target]

        mask = best_scores >= conf_threshold
        if not np.any(mask):
            latency_ms = (time.perf_counter() - t0) * 1000.0
            return [], round(latency_ms, 2)

        filtered_boxes = boxes_xywh[mask]
        filtered_scores = best_scores[mask]
        filtered_cls = np.array([target_ids[i] for i in best_idx_in_target[mask]], dtype=np.int32)

        h_orig, w_orig = frame.shape[:2]
        cx = filtered_boxes[:, 0]
        cy = filtered_boxes[:, 1]
        bw = filtered_boxes[:, 2]
        bh = filtered_boxes[:, 3]

        x1 = np.clip((cx - bw / 2.0 - dw) / scale, 0.0, float(w_orig))
        y1 = np.clip((cy - bh / 2.0 - dh) / scale, 0.0, float(h_orig))
        x2 = np.clip((cx + bw / 2.0 - dw) / scale, 0.0, float(w_orig))
        y2 = np.clip((cy + bh / 2.0 - dh) / scale, 0.0, float(h_orig))

        nms_boxes = np.stack([x1, y1, np.maximum(1.0, x2 - x1), np.maximum(1.0, y2 - y1)], axis=1).tolist()
        nms_scores = filtered_scores.astype(float).tolist()

        # Class-aware NMS via coordinate offset trick
        offset = filtered_cls.astype(np.float32) * 4096.0
        nms_boxes_cls = [
            [b[0] + float(offset[i]), b[1] + float(offset[i]), b[2], b[3]]
            for i, b in enumerate(nms_boxes)
        ]

        indices = cv2.dnn.NMSBoxes(nms_boxes_cls, nms_scores, conf_threshold, self.iou_threshold)
        detections: List[Detection] = []
        if len(indices) > 0:
            for idx in np.array(indices).flatten():
                cid = int(filtered_cls[idx])
                bbox = (float(x1[idx]), float(y1[idx]), float(x2[idx]), float(y2[idx]))
                if (bbox[2] - bbox[0]) < 8 or (bbox[3] - bbox[1]) < 8:
                    continue
                detections.append(
                    Detection(
                        bbox=bbox,
                        confidence=round(float(filtered_scores[idx]), 4),
                        class_id=cid,
                        label=self._classify_two_wheeler(cid, bbox),
                    )
                )

        latency_ms = (time.perf_counter() - t0) * 1000.0
        return detections, round(latency_ms, 2)


_DETECTOR_CACHE: Dict[str, BaseDetector] = {}


def get_detector(model_path: str, iou_threshold: float = 0.45) -> BaseDetector:
    """Return a cached detector instance for fast repeated frame inference."""
    key = f"{model_path}:{iou_threshold:.2f}"
    if key not in _DETECTOR_CACHE:
        _DETECTOR_CACHE[key] = YOLOOnnxDetector(model_path=model_path, iou_threshold=iou_threshold)
    return _DETECTOR_CACHE[key]

