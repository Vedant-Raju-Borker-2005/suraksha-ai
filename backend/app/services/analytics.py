"""Authority Analytics, Smart Safety Score, Heatmaps, and Risk Pattern Intelligence."""

from collections import Counter, defaultdict
from typing import Any, Dict, List
from sqlalchemy.orm import Session
from ..ai.near_miss import discover_black_spots, recommend_interventions
from ..models import Camera, NearMissIncident, VideoSession


def compute_overview_analytics(db: Session) -> Dict[str, Any]:
    cameras = db.query(Camera).all()
    sessions = db.query(VideoSession).order_by(VideoSession.created_at.desc()).all()
    incidents = db.query(NearMissIncident).order_by(NearMissIncident.timestamp.desc()).all()

    total_road_users = sum(s.total_road_users_detected or 0 for s in sessions)
    total_unique_tracks = sum(s.unique_tracks or 0 for s in sessions)
    total_near_misses = len(incidents)
    critical_events = sum(1 for i in incidents if i.risk_level == "CRITICAL")
    high_events = sum(1 for i in incidents if i.risk_level == "HIGH")
    vru_incidents = sum(1 for i in incidents if i.vru_involved)

    avg_latency = (
        round(sum(s.avg_latency_ms for s in sessions) / len(sessions), 2) if sessions else 0.0
    )

    interaction_counts = Counter(i.interaction_type for i in incidents)
    risk_level_counts = Counter(i.risk_level for i in incidents)

    # Aggregate detected class distribution across sessions
    class_totals: Dict[str, int] = defaultdict(int)
    for s in sessions:
        for k, v in (s.class_counts_json or {}).items():
            class_totals[k] += int(v)

    # Time-based incident buckets (by hour)
    hourly_buckets: Dict[str, Dict[str, int]] = defaultdict(lambda: {"count": 0, "critical": 0})
    for inc in incidents:
        hr_label = inc.timestamp.strftime("%H:00") if inc.timestamp else "00:00"
        hourly_buckets[hr_label]["count"] += 1
        if inc.risk_level == "CRITICAL":
            hourly_buckets[hr_label]["critical"] += 1

    hourly_series = [
        {"hour": hr, "incidents": data["count"], "critical": data["critical"]}
        for hr, data in sorted(hourly_buckets.items())
    ]

    black_spots = discover_black_spots(incidents)

    # Smart Safety Score per road segment
    segment_incidents: Dict[str, List[NearMissIncident]] = defaultdict(list)
    for inc in incidents:
        segment_incidents[inc.road_segment].append(inc)

    segment_scores: List[Dict[str, Any]] = []
    seen_segments = set()
    for cam in cameras:
        if cam.road_segment in seen_segments:
            continue
        seen_segments.add(cam.road_segment)
        seg_incs = segment_incidents.get(cam.road_segment, [])
        penalty = sum(
            18.0 if i.risk_level == "CRITICAL" else (11.0 if i.risk_level == "HIGH" else 5.0)
            for i in seg_incs
        )
        score = round(max(15.0, 100.0 - min(85.0, penalty)), 1)
        dominant = (
            Counter(i.interaction_type for i in seg_incs).most_common(1)[0][0]
            if seg_incs
            else "none_recorded"
        )
        recs = (
            recommend_interventions(dominant, any(i.vru_involved for i in seg_incs))
            if seg_incs
            else ["Continue routine monitoring; no near-miss clusters recorded yet"]
        )
        segment_scores.append(
            {
                "road_segment": cam.road_segment,
                "camera_id": cam.id,
                "safety_score": score,
                "incident_count": len(seg_incs),
                "dominant_risk_pattern": dominant,
                "recommendations": recs,
            }
        )

    segment_scores.sort(key=lambda s: s["safety_score"])

    return {
        "total_cameras": len(cameras),
        "active_cameras": sum(1 for c in cameras if c.status == "active"),
        "sessions_processed": len(sessions),
        "total_road_users_detected": total_road_users,
        "total_unique_tracks": total_unique_tracks,
        "total_near_misses": total_near_misses,
        "critical_events": critical_events,
        "high_events": high_events,
        "vru_incidents": vru_incidents,
        "vru_share_pct": round((vru_incidents / total_near_misses) * 100.0, 1) if total_near_misses else 0.0,
        "avg_inference_latency_ms": avg_latency,
        "interaction_breakdown": [
            {"type": k, "count": v} for k, v in interaction_counts.most_common()
        ],
        "risk_level_breakdown": [
            {"level": lvl, "count": risk_level_counts.get(lvl, 0)}
            for lvl in ("CRITICAL", "HIGH", "MEDIUM", "LOW")
        ],
        "class_distribution": [
            {"label": k, "count": v} for k, v in sorted(class_totals.items(), key=lambda x: -x[1])
        ],
        "hourly_trends": hourly_series,
        "black_spots": black_spots,
        "segment_safety_scores": segment_scores,
        "recent_sessions": [
            {
                "session_id": s.id,
                "camera_id": s.camera_id,
                "source_type": s.source_type,
                "source_name": s.source_name,
                "is_demo": s.is_demo,
                "frames_processed": s.frames_processed,
                "unique_tracks": s.unique_tracks,
                "peak_risk_score": s.peak_risk_score,
                "peak_risk_level": s.peak_risk_level,
                "avg_latency_ms": s.avg_latency_ms,
                "created_at": s.created_at.isoformat() if s.created_at else None,
            }
            for s in sessions[:10]
        ],
    }


def compute_spatial_heatmap(db: Session, cols: int = 12, rows: int = 8) -> Dict[str, Any]:
    """Compute normalized camera-plane heatmap grid from recorded near-miss coordinates."""
    incidents = db.query(NearMissIncident).all()
    grid = [[0.0 for _ in range(cols)] for _ in range(rows)]
    counts = [[0 for _ in range(cols)] for _ in range(rows)]

    for inc in incidents:
        cx = min(cols - 1, max(0, int(inc.image_x_norm * cols)))
        cy = min(rows - 1, max(0, int(inc.image_y_norm * rows)))
        grid[cy][cx] += float(inc.peak_risk_score)
        counts[cy][cx] += 1

    max_val = max((max(row) for row in grid), default=0.0)
    cells = []
    for r in range(rows):
        for c in range(cols):
            val = grid[r][c]
            cells.append(
                {
                    "row": r,
                    "col": c,
                    "count": counts[r][c],
                    "intensity": round(val / max_val, 3) if max_val > 0 else 0.0,
                    "risk_sum": round(val, 1),
                }
            )

    geo_points = [
        {
            "incident_id": inc.incident_id,
            "lat": inc.latitude,
            "lng": inc.longitude,
            "weight": round(inc.peak_risk_score / 100.0, 2),
            "risk_level": inc.risk_level,
            "interaction_type": inc.interaction_type,
        }
        for inc in incidents
    ]

    return {"cols": cols, "rows": rows, "cells": cells, "geo_points": geo_points}

