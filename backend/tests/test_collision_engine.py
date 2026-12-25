"""Unit tests for the Predictive Collision Intelligence Engine."""

from backend.app.ai.collision_engine import CollisionEngine, KinematicActor, classify_risk_level


def test_converging_motorcycle_pedestrian_is_high_or_critical():
    engine = CollisionEngine(horizon_sec=2.5)
    moto = KinematicActor(
        track_id=1, label="motorcycle", cx=150.0, cy=300.0, vx=160.0, vy=0.0, width=76.0, height=56.0, hits=6
    )
    ped = KinematicActor(
        track_id=2, label="person", cx=350.0, cy=375.0, vx=0.0, vy=-60.0, width=30.0, height=72.0, hits=6
    )
    res = engine.evaluate_pair(moto, ped, pixels_per_meter=22.0)
    assert res.risk_score >= 60.0
    assert res.risk_level in {"HIGH", "CRITICAL"}
    assert res.vru_involved is True
    assert res.ttc_sec is not None and res.ttc_sec > 0
    assert res.ttc_is_calibrated is True
    assert any("Vulnerable Road User" in r for r in res.reasons)


def test_parallel_traffic_not_flagged_by_proximity_alone():
    engine = CollisionEngine(horizon_sec=2.5)
    car_a = KinematicActor(
        track_id=1, label="car", cx=200.0, cy=250.0, vx=140.0, vy=0.0, width=90.0, height=55.0, hits=6
    )
    moto_b = KinematicActor(
        track_id=2, label="motorcycle", cx=205.0, cy=340.0, vx=142.0, vy=2.0, width=65.0, height=45.0, hits=6
    )
    res = engine.evaluate_pair(car_a, moto_b, pixels_per_meter=22.0)
    assert res.risk_level == "LOW"
    assert res.risk_score < 30.0


def test_diverging_objects_stay_low_risk():
    engine = CollisionEngine(horizon_sec=2.5)
    a = KinematicActor(track_id=1, label="car", cx=300.0, cy=300.0, vx=-120.0, vy=0.0, width=90.0, height=55.0, hits=6)
    b = KinematicActor(track_id=2, label="person", cx=390.0, cy=300.0, vx=40.0, vy=0.0, width=30.0, height=70.0, hits=6)
    res = engine.evaluate_pair(a, b, pixels_per_meter=None)
    assert res.risk_level == "LOW"
    assert res.ttc_is_calibrated is False


def test_rider_on_motorcycle_excluded_as_self_pair():
    engine = CollisionEngine(horizon_sec=2.5)
    moto = KinematicActor(
        track_id=1, label="motorcycle", cx=260.0, cy=285.0, vx=165.0, vy=0.0, width=110.0, height=100.0, hits=6
    )
    rider = KinematicActor(
        track_id=2, label="person", cx=255.0, cy=265.0, vx=160.0, vy=2.0, width=42.0, height=85.0, hits=6
    )
    res = engine.evaluate_pair(moto, rider, pixels_per_meter=22.0)
    assert res.risk_level == "LOW"
    assert res.risk_score < 30.0


def test_risk_thresholds():
    assert classify_risk_level(10.0) == "LOW"
    assert classify_risk_level(45.0) == "MEDIUM"
    assert classify_risk_level(68.0) == "HIGH"
    assert classify_risk_level(85.0) == "CRITICAL"
