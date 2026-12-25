"""Integration tests for FastAPI REST endpoints and validation."""

from fastapi.testclient import TestClient
from backend.app.main import app


def test_health_cameras_analytics_simulator_and_validation():
    with TestClient(app) as client:
        r_health = client.get("/api/health")
        assert r_health.status_code == 200
        assert r_health.json()["status"] == "ok"
        assert r_health.json()["model_ready"] is True

        r_cams = client.get("/api/cameras")
        assert r_cams.status_code == 200
        assert len(r_cams.json()) >= 4

        r_overview = client.get("/api/analytics/overview")
        assert r_overview.status_code == 200
        assert "segment_safety_scores" in r_overview.json()

        # Upload validation: reject unsupported extension
        r_bad = client.post(
            "/api/video/upload",
            files={"file": ("malware.exe", b"MZ...", "application/octet-stream")},
            data={"camera_id": "CAM-BLR-01"},
        )
        assert r_bad.status_code == 400

        # Simulator endpoint
        r_sim = client.post(
            "/api/simulator/run",
            json={
                "scenario_name": "API Sim Test",
                "actor_a": {"label": "motorcycle", "x": 140, "y": 320, "vx": 165, "vy": -8, "width": 78, "height": 58},
                "actor_b": {"label": "person", "x": 430, "y": 410, "vx": 0, "vy": -58, "width": 32, "height": 74},
                "pixels_per_meter": 22.0,
                "actor_a_speed_scale": 0.55,
                "early_warning_lead_sec": 0.8,
            },
        )
        assert r_sim.status_code == 200
        assert r_sim.json()["risk_reduction_pct"] > 0

        # End-to-end real YOLOv8n demo scenario pipeline test (converging vs safe)
        r_demo_risk = client.post("/api/video/demo/motorcycle_pedestrian_nearmiss")
        assert r_demo_risk.status_code == 200
        d_risk = r_demo_risk.json()
        assert d_risk["frames_processed"] > 20
        assert d_risk["peak_risk_score"] >= 60.0
        assert d_risk["near_miss_count"] >= 1

        r_demo_safe = client.post("/api/video/demo/safe_parallel_traffic")
        assert r_demo_safe.status_code == 200
        d_safe = r_demo_safe.json()
        assert d_safe["peak_risk_level"] == "LOW"
        assert d_safe["near_miss_count"] == 0

        # Clean up test demo rows so DB starts fresh
        client.post("/api/settings/data/reset-demo")
