"""Near-Miss Intelligence System: lifecycle detection, classification, heatmaps, and black spots."""

from dataclasses import dataclass, field
from datetime import datetime, timezone
import math
from typing import Any, Dict, List, Optional
import uuid
import numpy as np
from .collision_engine import PairRiskResult


@dataclass
class ActiveEpisode:
    pair_key: str
    start_frame: int
    last_frame: int
    consecutive_high_frames: int
    peak_risk_score: float
    peak_risk_level: str
    min_ttc_sec: Optional[float]
    min_distance_px: float
    min_distance_m: Optional[float]
    max_closing_speed_px_s: float
    best_pair_result: PairRiskResult
    center_x_norm: float
    center_y_norm: float
    recorded: bool = False


def classify_near_miss_type(pair: PairRiskResult) -> str:
    la, lb = pair.label_a, pair.label_b
    va = (pair.actor_a_snapshot.get("vx", 0.0), pair.actor_a_snapshot.get("vy", 0.0))
    vb = (pair.actor_b_snapshot.get("vx", 0.0), pair.actor_b_snapshot.get("vy", 0.0))
    sa = math.hypot(float(va[0]), float(va[1]))
    sb = math.hypot(float(vb[0]), float(vb[1]))
    angle_deg = 90.0
    if sa > 8.0 and sb > 8.0:
        cos_a = max(-1.0, min(1.0, (float(va[0]) * float(vb[0]) + float(va[1]) * float(vb[1])) / (sa * sb)))
        angle_deg = math.degrees(math.acos(cos_a))

    if "person" in (la, lb):
        return "pedestrian_conflict"
    if (la in {"motorcycle", "scooter", "bicycle"} or lb in {"motorcycle", "scooter", "bicycle"}) and 30.0 <= angle_deg <= 125.0:
        return "two_wheeler_cut_in"
    if angle_deg > 135.0:
        return "head_on_encroachment"
    if angle_deg < 30.0:
        return "unsafe_overtaking"
    return "intersection_cross_path"


def recommend_interventions(interaction_type: str, vru_involved: bool) -> List[str]:
    base = {
        "pedestrian_conflict": [
            "Install raised pedestrian crosswalk with reflective zebra markings",
            "Deploy predictive VRU warning beacon ahead of crossing zone",
            "Enforce 30 km/h urban speed calming near pedestrian conflict point",
        ],
        "two_wheeler_cut_in": [
            "Add dedicated two-wheeler channelization lane markings",
            "Install blind-spot convex mirrors and merge warning signage",
            "Introduce staggered stop lines at intersection approach",
        ],
        "unsafe_overtaking": [
            "Enforce no-overtaking solid center-line markings",
            "Deploy speed-feedback display signs on approach corridor",
        ],
        "head_on_encroachment": [
            "Install flexible median delineators to prevent lane encroachment",
            "Upgrade road-edge retro-reflective studs and lane lighting",
        ],
        "intersection_cross_path": [
            "Optimize signal all-red clearance interval by 1.5 seconds",
            "Add advance intersection conflict warning signs",
        ],
    }
    recs = list(base.get(interaction_type, base["intersection_cross_path"]))
    if vru_involved and "Prioritize vulnerable road user signal phase" not in recs:
        recs.append("Prioritize vulnerable road user signal phase / leading pedestrian interval")
    return recs


class NearMissTracker:
    """Detects near-miss episodes where high-risk interactions resolve without sustained crash."""

    def __init__(self, risk_threshold: float = 60.0, min_consecutive_frames: int = 2) -> None:
        self.risk_threshold = risk_threshold
        self.min_consecutive_frames = min_consecutive_frames
        self.active_episodes: Dict[str, ActiveEpisode] = {}
        self.emitted_pair_keys: set[str] = set()

    def _finalize_episode(
        self,
        ep: ActiveEpisode,
        camera_meta: Dict[str, Any],
        session_id: Optional[str],
        is_demo: bool,
    ) -> Dict[str, Any]:
        pair = ep.best_pair_result
        interaction_type = classify_near_miss_type(pair)
        inc_id = f"NM-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
        return {
            "incident_id": inc_id,
            "session_id": session_id,
            "camera_id": camera_meta["id"],
            "timestamp": datetime.now(timezone.utc),
            "frame_index": ep.last_frame,
            "location_name": camera_meta["location_name"],
            "road_segment": camera_meta["road_segment"],
            "latitude": camera_meta["latitude"],
            "longitude": camera_meta["longitude"],
            "interaction_type": interaction_type,
            "primary_actor_class": pair.label_a,
            "secondary_actor_class": pair.label_b,
            "primary_track_id": pair.track_a_id,
            "secondary_track_id": pair.track_b_id,
            "vru_involved": pair.vru_involved,
            "peak_risk_score": round(ep.peak_risk_score, 1),
            "risk_level": ep.peak_risk_level,
            "min_ttc_sec": ep.min_ttc_sec,
            "ttc_is_calibrated": pair.ttc_is_calibrated,
            "min_distance_px": round(ep.min_distance_px, 2),
            "min_distance_m": ep.min_distance_m,
            "closing_speed_px_s": round(ep.max_closing_speed_px_s, 2),
            "image_x_norm": round(max(0.0, min(1.0, ep.center_x_norm)), 4),
            "image_y_norm": round(max(0.0, min(1.0, ep.center_y_norm)), 4),
            "reasons_json": pair.reasons,
            "recommendations_json": recommend_interventions(interaction_type, pair.vru_involved),
            "actor_snapshot_json": {
                "actor_a": pair.actor_a_snapshot,
                "actor_b": pair.actor_b_snapshot,
                "pixels_per_meter": camera_meta.get("pixels_per_meter"),
            },
            "acknowledged": False,
            "is_demo_event": is_demo,
            "notes": "",
        }

    def update(
        self,
        frame_index: int,
        frame_width: int,
        frame_height: int,
        pair_risks: List[PairRiskResult],
        camera_meta: Dict[str, Any],
        session_id: Optional[str] = None,
        is_demo: bool = False,
    ) -> List[Dict[str, Any]]:
        emitted: List[Dict[str, Any]] = []
        current_by_key = {p.pair_key: p for p in pair_risks}

        for pair_key, pair in current_by_key.items():
            mid_x = (
                float(pair.actor_a_snapshot["x"]) + float(pair.actor_b_snapshot["x"])
            ) / (2.0 * max(1, frame_width))
            mid_y = (
                float(pair.actor_a_snapshot["y"]) + float(pair.actor_b_snapshot["y"])
            ) / (2.0 * max(1, frame_height))

            if pair.risk_score >= self.risk_threshold:
                ep = self.active_episodes.get(pair_key)
                if ep is None:
                    self.active_episodes[pair_key] = ActiveEpisode(
                        pair_key=pair_key,
                        start_frame=frame_index,
                        last_frame=frame_index,
                        consecutive_high_frames=1,
                        peak_risk_score=pair.risk_score,
                        peak_risk_level=pair.risk_level,
                        min_ttc_sec=pair.ttc_sec,
                        min_distance_px=pair.cpa_distance_px,
                        min_distance_m=pair.cpa_distance_m,
                        max_closing_speed_px_s=pair.closing_speed_px_s,
                        best_pair_result=pair,
                        center_x_norm=mid_x,
                        center_y_norm=mid_y,
                    )
                else:
                    ep.last_frame = frame_index
                    ep.consecutive_high_frames += 1
                    if pair.risk_score >= ep.peak_risk_score:
                        ep.peak_risk_score = pair.risk_score
                        ep.peak_risk_level = pair.risk_level
                        ep.best_pair_result = pair
                        ep.center_x_norm = mid_x
                        ep.center_y_norm = mid_y
                    if pair.ttc_sec is not None and (ep.min_ttc_sec is None or pair.ttc_sec < ep.min_ttc_sec):
                        ep.min_ttc_sec = pair.ttc_sec
                    if pair.cpa_distance_px < ep.min_distance_px:
                        ep.min_distance_px = pair.cpa_distance_px
                        ep.min_distance_m = pair.cpa_distance_m
                    ep.max_closing_speed_px_s = max(ep.max_closing_speed_px_s, pair.closing_speed_px_s)
            else:
                ep = self.active_episodes.get(pair_key)
                if ep is not None and pair.risk_score < 42.0:
                    # Danger resolved cleanly without sustained collision -> emit near-miss
                    if ep.consecutive_high_frames >= self.min_consecutive_frames and pair_key not in self.emitted_pair_keys:
                        emitted.append(self._finalize_episode(ep, camera_meta, session_id, is_demo))
                        self.emitted_pair_keys.add(pair_key)
                    self.active_episodes.pop(pair_key, None)

        # Clean up episodes whose tracks disappeared after high risk
        stale_keys = [k for k, ep in self.active_episodes.items() if frame_index - ep.last_frame >= 4]
        for k in stale_keys:
            ep = self.active_episodes.pop(k)
            if ep.consecutive_high_frames >= self.min_consecutive_frames and k not in self.emitted_pair_keys:
                emitted.append(self._finalize_episode(ep, camera_meta, session_id, is_demo))
                self.emitted_pair_keys.add(k)

        return emitted

    def flush(
        self,
        camera_meta: Dict[str, Any],
        session_id: Optional[str] = None,
        is_demo: bool = False,
    ) -> List[Dict[str, Any]]:
        """Flush remaining qualified episodes at end of video stream."""
        emitted: List[Dict[str, Any]] = []
        for k, ep in list(self.active_episodes.items()):
            if ep.consecutive_high_frames >= self.min_consecutive_frames and k not in self.emitted_pair_keys:
                emitted.append(self._finalize_episode(ep, camera_meta, session_id, is_demo))
                self.emitted_pair_keys.add(k)
        self.active_episodes.clear()
        return emitted


def discover_black_spots(incidents: List[Any], radius_deg: float = 0.004) -> List[Dict[str, Any]]:
    """Cluster geo-located near-miss incidents to discover recurring road black spots."""
    if not incidents:
        return []

    visited = [False] * len(incidents)
    clusters: List[Dict[str, Any]] = []

    for i, inc in enumerate(incidents):
        if visited[i]:
            continue
        visited[i] = True
        group = [inc]
        for j in range(i + 1, len(incidents)):
            if visited[j]:
                continue
            d = math.hypot(inc.latitude - incidents[j].latitude, inc.longitude - incidents[j].longitude)
            if d <= radius_deg:
                visited[j] = True
                group.append(incidents[j])

        avg_lat = float(np.mean([g.latitude for g in group]))
        avg_lon = float(np.mean([g.longitude for g in group]))
        avg_risk = float(np.mean([g.peak_risk_score for g in group]))
        crit_count = sum(1 for g in group if g.risk_level == "CRITICAL")
        high_count = sum(1 for g in group if g.risk_level == "HIGH")
        types: Dict[str, int] = {}
        for g in group:
            types[g.interaction_type] = types.get(g.interaction_type, 0) + 1
        dominant_type = max(types.items(), key=lambda kv: kv[1])[0]

        severity_index = round(min(100.0, avg_risk * (0.75 + 0.12 * len(group)) + crit_count * 5.0), 1)
        clusters.append(
            {
                "black_spot_id": f"BS-{len(clusters) + 1:02d}",
                "road_segment": group[0].road_segment,
                "location_name": group[0].location_name,
                "latitude": round(avg_lat, 6),
                "longitude": round(avg_lon, 6),
                "incident_count": len(group),
                "critical_count": crit_count,
                "high_count": high_count,
                "avg_risk_score": round(avg_risk, 1),
                "severity_index": severity_index,
                "dominant_interaction": dominant_type,
                "recommended_action": recommend_interventions(dominant_type, True)[0],
            }
        )

    clusters.sort(key=lambda c: (c["incident_count"], c["severity_index"]), reverse=True)
    return clusters

