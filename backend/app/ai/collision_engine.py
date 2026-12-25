"""Predictive Collision Intelligence Engine with VRU Priority and Explainable AI."""

from dataclasses import dataclass
import math
from typing import Dict, List, Optional, Tuple
import numpy as np
from .detector import VRU_CLASSES
from .tracker import Track


MASS_RISK_WEIGHT = {
    "person": 0.4,
    "bicycle": 0.6,
    "scooter": 0.85,
    "motorcycle": 1.0,
    "car": 1.35,
    "bus": 1.7,
    "truck": 1.8,
}


@dataclass
class KinematicActor:
    track_id: int
    label: str
    cx: float
    cy: float
    vx: float
    vy: float
    width: float
    height: float
    hits: int = 5
    uncertainty_px: float = 6.0

    @property
    def is_vru(self) -> bool:
        return self.label in VRU_CLASSES


@dataclass
class PairRiskResult:
    pair_key: str
    track_a_id: int
    track_b_id: int
    label_a: str
    label_b: str
    vru_involved: bool
    risk_score: float
    risk_level: str
    ttc_sec: Optional[float]
    ttc_is_calibrated: bool
    cpa_distance_px: float
    cpa_distance_m: Optional[float]
    closing_speed_px_s: float
    intersection_point: Optional[Tuple[float, float]]
    reasons: List[str]
    factor_breakdown: Dict[str, float]
    warning_message: str
    actor_a_snapshot: Dict[str, float | str]
    actor_b_snapshot: Dict[str, float | str]


def classify_risk_level(score: float) -> str:
    if score >= 80.0:
        return "CRITICAL"
    if score >= 60.0:
        return "HIGH"
    if score >= 30.0:
        return "MEDIUM"
    return "LOW"


def warning_banner_for_level(level: str) -> str:
    return {
        "LOW": "Safe movement",
        "MEDIUM": "Exercise caution",
        "HIGH": "Potential collision detected",
        "CRITICAL": "Immediate danger detected",
    }.get(level, "Safe movement")


def predict_trajectory(
    actor: KinematicActor,
    horizon_sec: float = 2.5,
    steps: int = 10,
) -> Tuple[List[List[float]], List[float]]:
    """Roll out damped constant-velocity path with growing positional uncertainty."""
    dt = horizon_sec / max(1, steps)
    pts: List[List[float]] = []
    radii: List[float] = []
    speed = math.hypot(actor.vx, actor.vy)
    for k in range(1, steps + 1):
        t = k * dt
        # Slight kinematic damping for long horizons prevents runaway linear extrapolation
        damp = 1.0 - 0.06 * t
        px = actor.cx + actor.vx * t * damp
        py = actor.cy + actor.vy * t * damp
        sigma = actor.uncertainty_px + (0.12 * speed + 8.0) * t
        pts.append([round(px, 2), round(py, 2)])
        radii.append(round(sigma, 2))
    return pts, radii


def _segment_intersection(
    p1: Tuple[float, float],
    p2: Tuple[float, float],
    p3: Tuple[float, float],
    p4: Tuple[float, float],
) -> Optional[Tuple[float, float]]:
    x1, y1 = p1
    x2, y2 = p2
    x3, y3 = p3
    x4, y4 = p4
    denom = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    if abs(denom) < 1e-6:
        return None
    t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / denom
    u = -((x1 - x2) * (y1 - y3) - (y1 - y2) * (x1 - x3)) / denom
    if 0.0 <= t <= 1.0 and 0.0 <= u <= 1.0:
        return (round(x1 + t * (x2 - x1), 2), round(y1 + t * (y2 - y1), 2))
    return None


class CollisionEngine:
    """Evaluates multi-actor trajectories for predicted intersections and collision risk."""

    def __init__(self, horizon_sec: float = 2.5) -> None:
        self.horizon_sec = horizon_sec

    @staticmethod
    def track_to_actor(tr: Track) -> KinematicActor:
        cx, cy = tr.kf.center
        vx, vy = tr.kf.velocity
        bx1, by1, bx2, by2 = tr.kf.bbox()
        return KinematicActor(
            track_id=tr.track_id,
            label=tr.label,
            cx=cx,
            cy=cy,
            vx=vx,
            vy=vy,
            width=max(10.0, bx2 - bx1),
            height=max(10.0, by2 - by1),
            hits=tr.hits,
            uncertainty_px=tr.kf.position_uncertainty,
        )

    def evaluate_pair(
        self,
        a: KinematicActor,
        b: KinematicActor,
        pixels_per_meter: Optional[float] = None,
    ) -> PairRiskResult:
        # Order pair deterministically
        if a.track_id > b.track_id:
            a, b = b, a

        pair_key = f"{a.track_id}-{b.track_id}"
        dp = np.array([b.cx - a.cx, b.cy - a.cy], dtype=np.float64)
        dv = np.array([b.vx - a.vx, b.vy - a.vy], dtype=np.float64)

        dist_now = float(np.linalg.norm(dp))
        rel_speed = float(np.linalg.norm(dv))
        speed_a = math.hypot(a.vx, a.vy)
        speed_b = math.hypot(b.vx, b.vy)

        # Effective collision envelope radius derived from both bounding-box footprints
        eff_rad_a = 0.44 * math.sqrt(a.width * a.height)
        eff_rad_b = 0.44 * math.sqrt(b.width * b.height)
        collision_radius = max(24.0, eff_rad_a + eff_rad_b)

        # Closing speed: positive when distance is shrinking
        if dist_now > 1e-5:
            closing_speed = float(-np.dot(dp, dv) / dist_now)
        else:
            closing_speed = rel_speed

        # Closest Point of Approach (CPA)
        if rel_speed > 2.0:
            t_cpa_raw = float(-np.dot(dp, dv) / (np.dot(dv, dv) + 1e-6))
            t_cpa = max(0.0, min(self.horizon_sec, t_cpa_raw))
        else:
            t_cpa_raw = self.horizon_sec
            t_cpa = self.horizon_sec

        dp_cpa = dp + dv * t_cpa
        d_cpa = float(np.linalg.norm(dp_cpa))
        cpa_ratio = d_cpa / collision_radius

        # Future trajectory segment intersection check
        p_a_end = (a.cx + a.vx * self.horizon_sec, a.cy + a.vy * self.horizon_sec)
        p_b_end = (b.cx + b.vx * self.horizon_sec, b.cy + b.vy * self.horizon_sec)
        inter_pt = _segment_intersection((a.cx, a.cy), p_a_end, (b.cx, b.cy), p_b_end)

        # Heading angle difference
        heading_diff_deg = 0.0
        if speed_a > 8.0 and speed_b > 8.0:
            cos_h = max(-1.0, min(1.0, (a.vx * b.vx + a.vy * b.vy) / (speed_a * speed_b)))
            heading_diff_deg = math.degrees(math.acos(cos_h))

        # Ignore completely stationary noise pairs
        if speed_a < 10.0 and speed_b < 10.0:
            return self._build_low_result(a, b, pair_key, dist_now, closing_speed, pixels_per_meter)

        # Rider-on-two-wheeler self-pair guard: a person co-located and co-moving with a motorcycle/scooter/bicycle is its rider
        labels = {a.label, b.label}
        if "person" in labels and bool(labels & {"motorcycle", "scooter", "bicycle"}):
            ped, bike = (a, b) if a.label == "person" else (b, a)
            dx_rel = abs(ped.cx - bike.cx)
            dy_rel = abs(ped.cy - bike.cy)
            vel_diff = math.hypot(ped.vx - bike.vx, ped.vy - bike.vy)
            if dx_rel < bike.width * 0.55 and dy_rel < bike.height * 0.75 and vel_diff < 35.0:
                return self._build_low_result(
                    a,
                    b,
                    pair_key,
                    dist_now,
                    closing_speed,
                    pixels_per_meter,
                    extra_reason="Detected rider co-moving on same two-wheeler (excluded self-pair)",
                )

        # Parallel safe traffic guard: moving similarly with negligible closing speed -> NOT dangerous
        is_parallel_safe = (
            speed_a > 12.0
            and speed_b > 12.0
            and heading_diff_deg < 22.0
            and closing_speed < 18.0
            and dist_now > collision_radius * 0.95
        )
        if is_parallel_safe:
            return self._build_low_result(
                a,
                b,
                pair_key,
                d_cpa,
                closing_speed,
                pixels_per_meter,
                extra_reason="Parallel same-direction flow with low closing velocity",
            )

        # 1. CPA Proximity & Convergence Score (0 - 36)
        if closing_speed > 10.0 or dist_now < collision_radius * 0.9:
            prox_norm = max(0.0, 1.0 - max(0.0, cpa_ratio - 0.55) / 1.75)
            cpa_score = 36.0 * (prox_norm ** 1.25)
        else:
            cpa_score = 0.0

        # 2. Time-to-Collision Urgency Score (0 - 30)
        ttc_sec: Optional[float] = None
        if closing_speed > 12.0 and cpa_ratio < 2.2:
            ttc_sec = round(max(0.05, t_cpa if t_cpa_raw >= 0 else dist_now / max(1.0, closing_speed)), 2)
            ttc_urgency = 30.0 * math.exp(-0.78 * ttc_sec)
        elif dist_now < collision_radius * 0.95 and rel_speed > 10.0:
            ttc_sec = 0.1
            ttc_urgency = 28.0
        else:
            ttc_urgency = 0.0

        # 3. Closing Speed & Momentum Disparity Score (0 - 20)
        max_mass = max(MASS_RISK_WEIGHT.get(a.label, 1.0), MASS_RISK_WEIGHT.get(b.label, 1.0))
        closing_norm = min(1.0, max(0.0, closing_speed) / 190.0)
        momentum_score = 20.0 * closing_norm * min(1.25, 0.72 + 0.28 * max_mass)

        # 4. Path Intersection & Stopping Distance Deficit Score (0 - 16)
        stopping_deficit_score = 0.0
        stopping_insufficient = False
        if inter_pt is not None:
            stopping_deficit_score += 7.0
        if pixels_per_meter and pixels_per_meter > 1.0:
            v_rel_mps = max(0.0, closing_speed) / pixels_per_meter
            # Reaction time 0.75s + dry/wet urban road deceleration 5.2 m/s^2
            stopping_dist_m = v_rel_mps * 0.75 + (v_rel_mps ** 2) / (2.0 * 5.2)
            clearance_m = max(0.0, (dist_now - collision_radius * 0.65) / pixels_per_meter)
            if stopping_dist_m > clearance_m and closing_speed > 15.0:
                stopping_insufficient = True
                deficit_ratio = min(1.0, (stopping_dist_m - clearance_m) / max(1.0, stopping_dist_m))
                stopping_deficit_score += 9.0 * deficit_ratio
        else:
            # Uncalibrated pixel-space kinematic stopping proxy (~0.85s reaction + braking margin)
            kinematic_stop_px = max(0.0, closing_speed) * 1.15
            if kinematic_stop_px > max(0.0, dist_now - collision_radius * 0.7) and closing_speed > 20.0:
                stopping_insufficient = True
                stopping_deficit_score += 7.5

        base_score = cpa_score + ttc_urgency + momentum_score + stopping_deficit_score

        # 5. VRU Priority Multiplier
        vru_involved = a.is_vru or b.is_vru
        has_ped_or_cycle = a.label in {"person", "bicycle"} or b.label in {"person", "bicycle"}
        has_motorized = a.label in {"motorcycle", "scooter", "car", "bus", "truck"} or b.label in {
            "motorcycle",
            "scooter",
            "car",
            "bus",
            "truck",
        }
        vru_bonus = 0.0
        if has_ped_or_cycle and has_motorized and base_score > 12.0:
            vru_bonus = base_score * 0.25
        elif vru_involved and base_score > 12.0:
            vru_bonus = base_score * 0.14

        # 6. Track stability / uncertainty damping (avoids 1-frame track spikes)
        min_hits = min(a.hits, b.hits)
        stability = min(1.0, 0.55 + 0.15 * max(0, min_hits - 1))
        avg_unc = 0.5 * (a.uncertainty_px + b.uncertainty_px)
        unc_factor = max(0.75, 1.0 - max(0.0, avg_unc - 14.0) / 80.0)

        # Diverging objects cannot be high collision risk unless already overlapping
        if closing_speed <= 0.0 and dist_now > collision_radius * 0.9:
            final_score = min(22.0, base_score * 0.25)
        else:
            final_score = min(100.0, (base_score + vru_bonus) * stability * unc_factor)

        final_score = round(final_score, 1)
        risk_level = classify_risk_level(final_score)

        reasons = self._explain_reasons(
            a=a,
            b=b,
            risk_level=risk_level,
            vru_involved=vru_involved,
            has_ped_or_cycle=has_ped_or_cycle,
            closing_speed=closing_speed,
            ttc_sec=ttc_sec,
            ttc_is_calibrated=bool(pixels_per_meter),
            inter_pt=inter_pt,
            stopping_insufficient=stopping_insufficient,
            cpa_ratio=cpa_ratio,
        )

        cpa_distance_m = round(d_cpa / pixels_per_meter, 2) if pixels_per_meter else None
        return PairRiskResult(
            pair_key=pair_key,
            track_a_id=a.track_id,
            track_b_id=b.track_id,
            label_a=a.label,
            label_b=b.label,
            vru_involved=vru_involved,
            risk_score=final_score,
            risk_level=risk_level,
            ttc_sec=ttc_sec,
            ttc_is_calibrated=bool(pixels_per_meter),
            cpa_distance_px=round(d_cpa, 2),
            cpa_distance_m=cpa_distance_m,
            closing_speed_px_s=round(closing_speed, 2),
            intersection_point=inter_pt,
            reasons=reasons,
            factor_breakdown={
                "cpa_proximity": round(cpa_score, 1),
                "ttc_urgency": round(ttc_urgency, 1),
                "closing_momentum": round(momentum_score, 1),
                "stopping_intersection": round(stopping_deficit_score, 1),
                "vru_priority_bonus": round(vru_bonus, 1),
            },
            warning_message=warning_banner_for_level(risk_level),
            actor_a_snapshot={
                "label": a.label,
                "x": round(a.cx, 2),
                "y": round(a.cy, 2),
                "vx": round(a.vx, 2),
                "vy": round(a.vy, 2),
                "width": round(a.width, 2),
                "height": round(a.height, 2),
            },
            actor_b_snapshot={
                "label": b.label,
                "x": round(b.cx, 2),
                "y": round(b.cy, 2),
                "vx": round(b.vx, 2),
                "vy": round(b.vy, 2),
                "width": round(b.width, 2),
                "height": round(b.height, 2),
            },
        )

    def _build_low_result(
        self,
        a: KinematicActor,
        b: KinematicActor,
        pair_key: str,
        d_cpa: float,
        closing_speed: float,
        pixels_per_meter: Optional[float],
        extra_reason: Optional[str] = None,
    ) -> PairRiskResult:
        reasons = [extra_reason] if extra_reason else ["No converging collision trajectory detected"]
        return PairRiskResult(
            pair_key=pair_key,
            track_a_id=a.track_id,
            track_b_id=b.track_id,
            label_a=a.label,
            label_b=b.label,
            vru_involved=a.is_vru or b.is_vru,
            risk_score=5.0,
            risk_level="LOW",
            ttc_sec=None,
            ttc_is_calibrated=bool(pixels_per_meter),
            cpa_distance_px=round(d_cpa, 2),
            cpa_distance_m=round(d_cpa / pixels_per_meter, 2) if pixels_per_meter else None,
            closing_speed_px_s=round(closing_speed, 2),
            intersection_point=None,
            reasons=reasons,
            factor_breakdown={
                "cpa_proximity": 0.0,
                "ttc_urgency": 0.0,
                "closing_momentum": 0.0,
                "stopping_intersection": 0.0,
                "vru_priority_bonus": 0.0,
            },
            warning_message="Safe movement",
            actor_a_snapshot={
                "label": a.label,
                "x": round(a.cx, 2),
                "y": round(a.cy, 2),
                "vx": round(a.vx, 2),
                "vy": round(a.vy, 2),
                "width": round(a.width, 2),
                "height": round(a.height, 2),
            },
            actor_b_snapshot={
                "label": b.label,
                "x": round(b.cx, 2),
                "y": round(b.cy, 2),
                "vx": round(b.vx, 2),
                "vy": round(b.vy, 2),
                "width": round(b.width, 2),
                "height": round(b.height, 2),
            },
        )

    @staticmethod
    def _explain_reasons(
        *,
        a: KinematicActor,
        b: KinematicActor,
        risk_level: str,
        vru_involved: bool,
        has_ped_or_cycle: bool,
        closing_speed: float,
        ttc_sec: Optional[float],
        ttc_is_calibrated: bool,
        inter_pt: Optional[Tuple[float, float]],
        stopping_insufficient: bool,
        cpa_ratio: float,
    ) -> List[str]:
        reasons: List[str] = []
        if risk_level == "LOW":
            return ["Trajectories maintain safe separation margin"]

        reasons.append(
            f"{a.label.title()} (#{a.track_id}) and {b.label.title()} (#{b.track_id}) on converging course"
        )
        if inter_pt is not None:
            reasons.append("Potential trajectory intersection predicted ahead")
        if closing_speed > 35.0:
            reasons.append(f"Closing gap rapidly ({round(closing_speed)} px/s relative convergence)")
        if ttc_sec is not None:
            mode_label = "calibrated metric estimate" if ttc_is_calibrated else "pixel-kinematic proxy"
            reasons.append(f"Estimated time-to-closest-approach ~{ttc_sec:.2f}s ({mode_label})")
        if stopping_insufficient:
            reasons.append("Insufficient stopping distance estimated under current speed")
        if has_ped_or_cycle:
            reasons.append("Vulnerable Road User (pedestrian/cyclist) priority weighting applied")
        elif vru_involved:
            reasons.append("Two-wheeler rider vulnerability weighting applied")
        if cpa_ratio < 1.1:
            reasons.append("Predicted minimum separation enters safety envelope")
        return reasons

    def evaluate_tracks(
        self,
        tracks: List[Track],
        pixels_per_meter: Optional[float] = None,
    ) -> List[PairRiskResult]:
        actors = [self.track_to_actor(t) for t in tracks]
        results: List[PairRiskResult] = []
        for i in range(len(actors)):
            for j in range(i + 1, len(actors)):
                res = self.evaluate_pair(actors[i], actors[j], pixels_per_meter=pixels_per_meter)
                results.append(res)
        results.sort(key=lambda r: r.risk_score, reverse=True)
        return results
