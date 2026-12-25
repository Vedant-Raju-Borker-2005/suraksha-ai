"""Unit tests for Near-Miss lifecycle detection and black spot discovery."""

from datetime import datetime, timezone
from types import SimpleNamespace
from backend.app.ai.collision_engine import CollisionEngine, KinematicActor
from backend.app.ai.near_miss import NearMissTracker, discover_black_spots


def test_near_miss_lifecycle_emits_when_conflict_resolves():
    engine = CollisionEngine()
    nm_tracker = NearMissTracker(risk_threshold=60.0, min_consecutive_frames=2)
    cam = {
        "id": "CAM-TEST",
        "location_name": "Test Junction",
        "road_segment": "Test Corridor",
        "latitude": 12.91,
        "longitude": 77.62,
        "pixels_per_meter": 22.0,
    }

    # Two frames of high risk converging
    for f_idx in (0, 1, 2):
        a = KinematicActor(1, "motorcycle", 180 + f_idx * 15, 300, 170, 0, 76, 56, hits=5)
        b = KinematicActor(2, "person", 350, 360 - f_idx * 8, 0, -60, 30, 72, hits=5)
        pr = engine.evaluate_pair(a, b, pixels_per_meter=22.0)
        assert pr.risk_score >= 60.0
        emitted = nm_tracker.update(f_idx, 960, 540, [pr], cam, session_id="S1", is_demo=False)
        assert emitted == []

    # Danger clears (diverging after passing safely)
    a_safe = KinematicActor(1, "motorcycle", 420, 300, 170, 0, 76, 56, hits=6)
    b_safe = KinematicActor(2, "person", 350, 220, 0, -60, 30, 72, hits=6)
    pr_safe = engine.evaluate_pair(a_safe, b_safe, pixels_per_meter=22.0)
    assert pr_safe.risk_score < 42.0
    emitted = nm_tracker.update(3, 960, 540, [pr_safe], cam, session_id="S1", is_demo=False)
    assert len(emitted) == 1
    assert emitted[0]["interaction_type"] == "pedestrian_conflict"
    assert emitted[0]["vru_involved"] is True


def test_black_spot_clustering():
    incidents = [
        SimpleNamespace(
            latitude=12.9177,
            longitude=77.6238,
            peak_risk_score=84.0,
            risk_level="CRITICAL",
            interaction_type="pedestrian_conflict",
            road_segment="Silk Board Corridor",
            location_name="Silk Board Junction",
        ),
        SimpleNamespace(
            latitude=12.9179,
            longitude=77.6239,
            peak_risk_score=72.0,
            risk_level="HIGH",
            interaction_type="pedestrian_conflict",
            road_segment="Silk Board Corridor",
            location_name="Silk Board Junction",
        ),
        SimpleNamespace(
            latitude=18.5225,
            longitude=73.8412,
            peak_risk_score=65.0,
            risk_level="HIGH",
            interaction_type="two_wheeler_cut_in",
            road_segment="FC Road",
            location_name="FC Road Crossing",
        ),
    ]
    clusters = discover_black_spots(incidents)
    assert len(clusters) == 2
    assert clusters[0]["incident_count"] == 2
    assert clusters[0]["road_segment"] == "Silk Board Corridor"

