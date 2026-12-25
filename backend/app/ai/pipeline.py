"""End-to-End Video & Frame Processing Pipeline."""

import base64
import math
from typing import Any, Dict, List, Optional, Tuple
import cv2
import numpy as np
from .collision_engine import (
    CollisionEngine,
    PairRiskResult,
    classify_risk_level,
    predict_trajectory,
    warning_banner_for_level,
)
from .detector import BaseDetector, get_detector
from .near_miss import NearMissTracker
from .privacy import apply_privacy_blur
from .tracker import KalmanByteTracker, Track


RISK_COLORS_BGR = {
    "LOW": (180, 220, 40),       # Cyan-green
    "MEDIUM": (30, 190, 255),    # Amber
    "HIGH": (40, 115, 255),      # Orange-red
    "CRITICAL": (60, 50, 255),   # Bright Red
}


class SurakshaPipeline:
    """Per-stream stateful processing pipeline: Detection -> Tracking -> Collision -> Near-Miss."""

    def __init__(
        self,
        model_path: str,
        conf_threshold: float = 0.35,
        iou_threshold: float = 0.45,
        near_miss_threshold: float = 60.0,
        privacy_blur: bool = False,
        detector: Optional[BaseDetector] = None,
    ) -> None:
        self.detector = detector or get_detector(model_path, iou_threshold=iou_threshold)
        self.conf_threshold = conf_threshold
        self.privacy_blur = privacy_blur
        self.tracker = KalmanByteTracker()
        self.collision_engine = CollisionEngine(horizon_sec=2.5)
        self.near_miss_tracker = NearMissTracker(risk_threshold=near_miss_threshold)
        self.class_counts: Dict[str, int] = {}

    @staticmethod
    def _encode_jpeg_b64(frame: np.ndarray, quality: int = 80) -> str:
        ok, buf = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), quality])
        if not ok:
            return ""
        return base64.b64encode(buf.tobytes()).decode("ascii")

    def _draw_overlays(
        self,
        frame: np.ndarray,
        tracks: List[Track],
        pair_risks: List[PairRiskResult],
        frame_risk_score: float,
        frame_risk_level: str,
    ) -> np.ndarray:
        canvas = apply_privacy_blur(frame, tracks) if self.privacy_blur else frame.copy()

        # Highlight highest risk per track
        track_risk: Dict[int, str] = {}
        for pr in pair_risks:
            for tid in (pr.track_a_id, pr.track_b_id):
                prev = track_risk.get(tid, "LOW")
                order = {"LOW": 0, "MEDIUM": 1, "HIGH": 2, "CRITICAL": 3}
                if order.get(pr.risk_level, 0) > order.get(prev, 0):
                    track_risk[tid] = pr.risk_level

        for tr in tracks:
            x1, y1, x2, y2 = [int(round(v)) for v in tr.kf.bbox()]
            lvl = track_risk.get(tr.track_id, "LOW")
            color = RISK_COLORS_BGR.get(lvl, (230, 190, 50))
            if lvl == "LOW" and tr.is_vru:
                color = (245, 210, 60)  # Electric cyan accent for VRU

            cv2.rectangle(canvas, (x1, y1), (x2, y2), color, 2)
            vru_tag = " [VRU]" if tr.is_vru else ""
            label_text = f"#{tr.track_id} {tr.label}{vru_tag} {int(tr.confidence * 100)}%"
            (tw, th), _ = cv2.getTextSize(label_text, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
            cv2.rectangle(canvas, (x1, max(0, y1 - th - 8)), (x1 + tw + 8, y1), color, -1)
            cv2.putText(
                canvas,
                label_text,
                (x1 + 4, max(12, y1 - 4)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (10, 14, 24),
                1,
                cv2.LINE_AA,
            )

            # Historical trail
            if len(tr.history) >= 2:
                pts = np.array([[int(px), int(py)] for px, py in tr.history[-15:]], dtype=np.int32)
                cv2.polylines(canvas, [pts], False, color, 2, cv2.LINE_AA)

            # Predicted future path
            actor = self.collision_engine.track_to_actor(tr)
            if math.hypot(actor.vx, actor.vy) > 12.0:
                pred_pts, _ = predict_trajectory(actor, horizon_sec=2.0, steps=6)
                last_pt = (int(actor.cx), int(actor.cy))
                for p in pred_pts:
                    nxt = (int(p[0]), int(p[1]))
                    cv2.line(canvas, last_pt, nxt, (255, 230, 100), 1, cv2.LINE_AA)
                    last_pt = nxt
                cv2.circle(canvas, last_pt, 4, (255, 230, 100), -1)

        # Draw active conflict lines & predicted intersection markers
        for pr in pair_risks[:3]:
            if pr.risk_score >= 30.0:
                a = pr.actor_a_snapshot
                b = pr.actor_b_snapshot
                p1 = (int(float(a["x"])), int(float(a["y"])))
                p2 = (int(float(b["x"])), int(float(b["y"])))
                c = RISK_COLORS_BGR.get(pr.risk_level, (40, 120, 255))
                cv2.line(canvas, p1, p2, c, 2, cv2.LINE_AA)
                if pr.intersection_point:
                    ix, iy = int(pr.intersection_point[0]), int(pr.intersection_point[1])
                    cv2.drawMarker(canvas, (ix, iy), c, cv2.MARKER_TILTED_CROSS, 16, 2)

        # Top HUD bar
        hud_color = RISK_COLORS_BGR.get(frame_risk_level, (180, 220, 40))
        cv2.rectangle(canvas, (8, 8), (380, 40), (15, 20, 34), -1)
        cv2.rectangle(canvas, (8, 8), (380, 40), hud_color, 1)
        cv2.putText(
            canvas,
            f"SURAKSHA RISK: {frame_risk_score:.1f}/100 [{frame_risk_level}]",
            (16, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            hud_color,
            2,
            cv2.LINE_AA,
        )
        return canvas

    def process_frame(
        self,
        frame: np.ndarray,
        frame_index: int,
        dt: float,
        camera_meta: Dict[str, Any],
        session_id: Optional[str] = None,
        is_demo: bool = False,
        include_image_b64: bool = True,
    ) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
        h, w = frame.shape[:2]
        detections, latency_ms = self.detector.detect(frame, conf_threshold=self.conf_threshold)
        for d in detections:
            self.class_counts[d.label] = self.class_counts.get(d.label, 0) + 1

        tracks = self.tracker.update(detections, dt=dt)
        ppm = camera_meta.get("pixels_per_meter")
        pair_risks = self.collision_engine.evaluate_tracks(tracks, pixels_per_meter=ppm)

        frame_risk_score = pair_risks[0].risk_score if pair_risks else 0.0
        frame_risk_level = classify_risk_level(frame_risk_score)

        new_near_misses = self.near_miss_tracker.update(
            frame_index=frame_index,
            frame_width=w,
            frame_height=h,
            pair_risks=pair_risks,
            camera_meta=camera_meta,
            session_id=session_id,
            is_demo=is_demo,
        )

        img_b64 = None
        if include_image_b64:
            annotated = self._draw_overlays(frame, tracks, pair_risks, frame_risk_score, frame_risk_level)
            img_b64 = self._encode_jpeg_b64(annotated)

        track_outs = []
        for tr in tracks:
            actor = self.collision_engine.track_to_actor(tr)
            pred_pts, unc_radii = predict_trajectory(actor, horizon_sec=2.5, steps=8)
            speed_px = round(math.hypot(actor.vx, actor.vy), 2)
            speed_kmh = round((speed_px / ppm) * 3.6, 1) if ppm else None
            track_outs.append(
                {
                    "track_id": tr.track_id,
                    "label": tr.label,
                    "raw_class_id": tr.class_id,
                    "confidence": tr.confidence,
                    "bbox": [round(v, 1) for v in tr.kf.bbox()],
                    "center": [round(actor.cx, 1), round(actor.cy, 1)],
                    "velocity_px_s": [round(actor.vx, 1), round(actor.vy, 1)],
                    "speed_px_s": speed_px,
                    "speed_kmh_est": speed_kmh,
                    "is_vru": tr.is_vru,
                    "vru_priority_note": "Priority protection active (VRU)" if tr.is_vru else None,
                    "trajectory_history": [[round(px, 1), round(py, 1)] for px, py in tr.history[-15:]],
                    "predicted_path": pred_pts,
                    "uncertainty_radii": unc_radii,
                }
            )

        pair_outs = [
            {
                "pair_key": pr.pair_key,
                "track_a_id": pr.track_a_id,
                "track_b_id": pr.track_b_id,
                "label_a": pr.label_a,
                "label_b": pr.label_b,
                "vru_involved": pr.vru_involved,
                "risk_score": pr.risk_score,
                "risk_level": pr.risk_level,
                "ttc_sec": pr.ttc_sec,
                "ttc_is_calibrated": pr.ttc_is_calibrated,
                "cpa_distance_px": pr.cpa_distance_px,
                "cpa_distance_m": pr.cpa_distance_m,
                "closing_speed_px_s": pr.closing_speed_px_s,
                "intersection_point": list(pr.intersection_point) if pr.intersection_point else None,
                "reasons": pr.reasons,
                "factor_breakdown": pr.factor_breakdown,
                "warning_message": pr.warning_message,
            }
            for pr in pair_risks[:10]
        ]

        frame_payload = {
            "frame_index": frame_index,
            "timestamp_sec": round(frame_index * dt, 2),
            "inference_latency_ms": latency_ms,
            "detector_backend": self.detector.backend_name,
            "active_tracks": track_outs,
            "pair_risks": pair_outs,
            "frame_risk_score": frame_risk_score,
            "frame_risk_level": frame_risk_level,
            "active_alert_banner": warning_banner_for_level(frame_risk_level),
            "new_near_misses": [nm["incident_id"] for nm in new_near_misses],
            "annotated_image_b64": img_b64,
        }
        return frame_payload, new_near_misses

