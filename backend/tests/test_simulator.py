"""Unit tests for What-If Counterfactual Collision Simulator."""

from backend.app.ai.simulator import run_what_if_simulation
from backend.app.schemas import ActorSimState, WhatIfSimulationRequest


def test_speed_reduction_and_early_warning_reduces_risk():
    req = WhatIfSimulationRequest(
        scenario_name="Motorcycle Slows & Early Warning",
        actor_a=ActorSimState(label="motorcycle", x=140.0, y=320.0, vx=165.0, vy=-8.0, width=78.0, height=58.0),
        actor_b=ActorSimState(label="person", x=430.0, y=410.0, vx=0.0, vy=-58.0, width=32.0, height=74.0),
        pixels_per_meter=22.0,
        actor_a_speed_scale=0.5,
        early_warning_lead_sec=1.0,
        braking_deceleration_scale=0.4,
    )
    res = run_what_if_simulation(req)
    assert res.is_simulation is True
    assert res.original_risk_score >= 60.0
    assert res.simulated_risk_score < res.original_risk_score
    assert res.risk_reduction_pct > 20.0
    assert "not guaranteed real-world outcomes" in res.disclaimer.lower()

