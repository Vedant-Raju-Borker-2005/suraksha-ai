"""Two-stage Kalman + IoU Multi-Object Tracker (ByteTrack-style) with persistent IDs."""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import numpy as np
from scipy.optimize import linear_sum_assignment
from .detector import Detection, VRU_CLASSES


def _bbox_iou(a: Tuple[float, float, float, float], b: Tuple[float, float, float, float]) -> float:
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    iw = max(0.0, ix2 - ix1)
    ih = max(0.0, iy2 - iy1)
    inter = iw * ih
    if inter <= 0.0:
        return 0.0
    area_a = max(1e-6, (ax2 - ax1) * (ay2 - ay1))
    area_b = max(1e-6, (bx2 - bx1) * (by2 - by1))
    return inter / (area_a + area_b - inter)


class ConstantVelocityKalman:
    """6-state Kalman Filter [cx, cy, w, h, vx, vy] for smooth pixel-space tracking."""

    def __init__(self, bbox: Tuple[float, float, float, float]) -> None:
        cx = (bbox[0] + bbox[2]) / 2.0
        cy = (bbox[1] + bbox[3]) / 2.0
        w = max(4.0, bbox[2] - bbox[0])
        h = max(4.0, bbox[3] - bbox[1])
        self.x = np.array([cx, cy, w, h, 0.0, 0.0], dtype=np.float64)
        self.P = np.diag([25.0, 25.0, 30.0, 30.0, 400.0, 400.0])
        self.Q_base = np.diag([4.0, 4.0, 6.0, 6.0, 85.0, 85.0])
        self.R = np.diag([12.0, 12.0, 18.0, 18.0])
        self.H = np.zeros((4, 6), dtype=np.float64)
        self.H[0, 0] = 1.0
        self.H[1, 1] = 1.0
        self.H[2, 2] = 1.0
        self.H[3, 3] = 1.0

    def predict(self, dt: float) -> Tuple[float, float, float, float]:
        F = np.eye(6, dtype=np.float64)
        F[0, 4] = dt
        F[1, 5] = dt
        self.x = F @ self.x
        self.x[2] = max(4.0, self.x[2])
        self.x[3] = max(4.0, self.x[3])
        self.P = F @ self.P @ F.T + self.Q_base * max(0.02, dt)
        return self.bbox()

    def update(self, bbox: Tuple[float, float, float, float]) -> None:
        cx = (bbox[0] + bbox[2]) / 2.0
        cy = (bbox[1] + bbox[3]) / 2.0
        w = max(4.0, bbox[2] - bbox[0])
        h = max(4.0, bbox[3] - bbox[1])
        z = np.array([cx, cy, w, h], dtype=np.float64)
        y = z - self.H @ self.x
        S = self.H @ self.P @ self.H.T + self.R
        K = self.P @ self.H.T @ np.linalg.inv(S)
        self.x = self.x + K @ y
        I = np.eye(6, dtype=np.float64)
        self.P = (I - K @ self.H) @ self.P

    def bbox(self) -> Tuple[float, float, float, float]:
        cx, cy, w, h = self.x[:4]
        return (cx - w / 2.0, cy - h / 2.0, cx + w / 2.0, cy + h / 2.0)

    @property
    def center(self) -> Tuple[float, float]:
        return (float(self.x[0]), float(self.x[1]))

    @property
    def velocity(self) -> Tuple[float, float]:
        return (float(self.x[4]), float(self.x[5]))

    @property
    def position_uncertainty(self) -> float:
        return float(np.sqrt(max(1.0, self.P[0, 0] + self.P[1, 1])))


@dataclass
class Track:
    track_id: int
    label: str
    class_id: int
    confidence: float
    kf: ConstantVelocityKalman
    hits: int = 1
    age: int = 1
    missed: int = 0
    history: List[Tuple[float, float]] = field(default_factory=list)
    class_votes: Dict[str, int] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.history:
            self.history.append(self.kf.center)
        self.class_votes[self.label] = self.class_votes.get(self.label, 0) + 1

    @property
    def is_vru(self) -> bool:
        return self.label in VRU_CLASSES

    def record_match(self, det: Detection) -> None:
        self.kf.update(det.bbox)
        self.confidence = det.confidence
        self.class_votes[det.label] = self.class_votes.get(det.label, 0) + 1
        self.label = max(self.class_votes.items(), key=lambda kv: kv[1])[0]
        self.class_id = det.class_id
        self.hits += 1
        self.missed = 0
        self.history.append(self.kf.center)
        if len(self.history) > 35:
            self.history = self.history[-35:]


class KalmanByteTracker:
    """Two-stage (high + low confidence) IoU + center-distance Kalman tracker."""

    def __init__(
        self,
        high_thresh: float = 0.42,
        low_thresh: float = 0.20,
        iou_thresh: float = 0.22,
        max_missed_frames: int = 12,
    ) -> None:
        self.high_thresh = high_thresh
        self.low_thresh = low_thresh
        self.iou_thresh = iou_thresh
        self.max_missed_frames = max_missed_frames
        self._next_id = 1
        self.tracks: List[Track] = []
        self.seen_track_ids: set[int] = set()

    def _associate(
        self,
        tracks: List[Track],
        detections: List[Detection],
        min_iou: float,
    ) -> Tuple[List[Tuple[int, int]], List[int], List[int]]:
        if not tracks or not detections:
            return [], list(range(len(tracks))), list(range(len(detections)))

        cost = np.full((len(tracks), len(detections)), 1e5, dtype=np.float64)
        for ti, tr in enumerate(tracks):
            tb = tr.kf.bbox()
            tcx, tcy = tr.kf.center
            tw = max(10.0, tb[2] - tb[0])
            th = max(10.0, tb[3] - tb[1])
            diag = np.hypot(tw, th)
            for di, det in enumerate(detections):
                iou = _bbox_iou(tb, det.bbox)
                dcx = (det.bbox[0] + det.bbox[2]) / 2.0
                dcy = (det.bbox[1] + det.bbox[3]) / 2.0
                dist_norm = np.hypot(dcx - tcx, dcy - tcy) / max(20.0, diag)
                # Allow association via IoU OR tight center-proximity for fast-moving two-wheelers
                if iou >= min_iou or dist_norm <= 0.85:
                    cls_penalty = 0.0 if (tr.is_vru == (det.label in VRU_CLASSES)) else 0.35
                    cost[ti, di] = (1.0 - iou) + 0.35 * dist_norm + cls_penalty

        row_ind, col_ind = linear_sum_assignment(cost)
        matched: List[Tuple[int, int]] = []
        unmatched_tracks = set(range(len(tracks)))
        unmatched_dets = set(range(len(detections)))

        for r, c in zip(row_ind, col_ind):
            if cost[r, c] < 1.85:
                matched.append((int(r), int(c)))
                unmatched_tracks.discard(int(r))
                unmatched_dets.discard(int(c))

        return matched, sorted(unmatched_tracks), sorted(unmatched_dets)

    def update(self, detections: List[Detection], dt: float = 1.0 / 15.0) -> List[Track]:
        dt = max(0.01, min(0.5, dt))
        for tr in self.tracks:
            tr.kf.predict(dt)
            tr.age += 1
            tr.missed += 1

        high_dets = [d for d in detections if d.confidence >= self.high_thresh]
        low_dets = [d for d in detections if self.low_thresh <= d.confidence < self.high_thresh]

        # Stage 1: match high-confidence detections with all active tracks
        matched_1, unmatched_tr_idx, unmatched_high_idx = self._associate(
            self.tracks, high_dets, self.iou_thresh
        )
        for ti, di in matched_1:
            self.tracks[ti].record_match(high_dets[di])

        # Stage 2: match low-confidence detections with remaining active tracks
        rem_tracks = [self.tracks[i] for i in unmatched_tr_idx]
        matched_2, rem_unmatched_sub, _ = self._associate(rem_tracks, low_dets, max(0.15, self.iou_thresh - 0.07))
        for sub_ti, di in matched_2:
            rem_tracks[sub_ti].record_match(low_dets[di])

        # Create new tracks for unmatched high-confidence detections
        for di in unmatched_high_idx:
            det = high_dets[di]
            tr = Track(
                track_id=self._next_id,
                label=det.label,
                class_id=det.class_id,
                confidence=det.confidence,
                kf=ConstantVelocityKalman(det.bbox),
            )
            self.seen_track_ids.add(self._next_id)
            self._next_id += 1
            self.tracks.append(tr)

        # Prune stale tracks
        self.tracks = [t for t in self.tracks if t.missed <= self.max_missed_frames]

        # Return tracks currently matched or recently seen (1-2 frames coasting)
        return [t for t in self.tracks if t.missed <= 2]

