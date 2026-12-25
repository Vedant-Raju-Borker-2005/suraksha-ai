"""What-If Counterfactual Collision Simulator built directly on CollisionEngine."""

import math
from typing import Dict, List
from .collision_engine import CollisionEngine, KinematicActor, predict_trajectory
from ..schemas import WhatIfSimulationRequest, WhatIfSimulationResponse


def _rotate_vec(vx: float, vy: float, angle_deg: float) -> tuple[float, float]:
    rad = math.radians(angle_deg)
    c, s = math.cos(rad), math.sin(rad)
    return (vx * c - vy * s, vx * s + vy * c)


def run_what_if_simulation(req: WhatIfSimulationRequest) -> WhatIfSimulationResponse:
    """Compare baseline collision prediction against counterfactual intervention parameters."""
    engine = CollisionEngine(horizon_sec=2.5)

    orig_a = KinematicActor(
        track_id=1,
        label=req.actor_a.label,
        cx=req.actor_a.x,
        cy=req.actor_a.y,
        vx=req.actor_a.vx,
        vy=req.actor_a.vy,
        width=req.actor_a.width,
        height=req.actor_a.height,
        hits=8,
        uncertainty_px=5.0,
    )
    orig_b = KinematicActor(
        track_id=2,
        label=req.actor_b.label,
        cx=req.actor_b.x,
        cy=req.actor_b.y,
        vx=req.actor_b.vx,
        vy=req.actor_b.vy,
        width=req.actor_b.width,
        height=req.actor_b.height,
        hits=8,
        uncertainty_px=5.0,
    )

    orig_res = engine.evaluate_pair(orig_a, orig_b, pixels_per_meter=req.pixels_per_meter)
    orig_path_a, _ = predict_trajectory(orig_a, horizon_sec=2.5, steps=12)
    orig_path_b, _ = predict_trajectory(orig_b, horizon_sec=2.5, steps=12)

    # Apply counterfactual interventions to Actor A (typically approaching vehicle/motorcycle)
    rvx, rvy = _rotate_vec(req.actor_a.vx, req.actor_a.vy, req.actor_a_heading_delta_deg)
    early_brake_factor = 1.0 - min(0.85, req.early_warning_lead_sec * req.braking_deceleration_scale * 0.45)
    eff_speed_scale = max(0.08, req.actor_a_speed_scale * early_brake_factor)
    sim_vx_a = rvx * eff_speed_scale
    sim_vy_a = rvy * eff_speed_scale

    # If early warning is issued, Actor A starts decelerating earlier (effective backward position gain / slower advance)
    sim_x_a = req.actor_a.x - 0.15 * req.early_warning_lead_sec * req.actor_a.vx
    sim_y_a = req.actor_a.y - 0.15 * req.early_warning_lead_sec * req.actor_a.vy

    # Apply crossing timing offset to Actor B (e.g. pedestrian crosses earlier or waits)
    sim_x_b = req.actor_b.x + req.actor_b.vx * req.actor_b_timing_offset_sec
    sim_y_b = req.actor_b.y + req.actor_b.vy * req.actor_b_timing_offset_sec

    sim_a = KinematicActor(
        track_id=1,
        label=req.actor_a.label,
        cx=sim_x_a,
        cy=sim_y_a,
        vx=sim_vx_a,
        vy=sim_vy_a,
        width=req.actor_a.width,
        height=req.actor_a.height,
        hits=8,
        uncertainty_px=5.0,
    )
    sim_b = KinematicActor(
        track_id=2,
        label=req.actor_b.label,
        cx=sim_x_b,
        cy=sim_y_b,
        vx=req.actor_b.vx,
        vy=req.actor_b.vy,
        width=req.actor_b.width,
        height=req.actor_b.height,
        hits=8,
        uncertainty_px=5.0,
    )

    sim_res = engine.evaluate_pair(sim_a, sim_b, pixels_per_meter=req.pixels_per_meter)
    sim_path_a, _ = predict_trajectory(sim_a, horizon_sec=2.5, steps=12)
    sim_path_b, _ = predict_trajectory(sim_b, horizon_sec=2.5, steps=12)

    if orig_res.risk_score > 0.1:
        reduction = ((orig_res.risk_score - sim_res.risk_score) / orig_res.risk_score) * 100.0
    else:
        reduction = 0.0

    return WhatIfSimulationResponse(
        scenario_name=req.scenario_name,
        is_simulation=True,
        disclaimer=(
            "Model-based counterfactual kinematic simulation using current motion estimates; "
            "results illustrate relative risk sensitivity and are not guaranteed real-world outcomes."
        ),
        original_risk_score=orig_res.risk_score,
        original_risk_level=orig_res.risk_level,
        original_ttc_sec=orig_res.ttc_sec,
        original_cpa_px=orig_res.cpa_distance_px,
        original_reasons=orig_res.reasons,
        simulated_risk_score=sim_res.risk_score,
        simulated_risk_level=sim_res.risk_level,
        simulated_ttc_sec=sim_res.ttc_sec,
        simulated_cpa_px=sim_res.cpa_distance_px,
        simulated_reasons=sim_res.reasons,
        risk_reduction_pct=round(reduction, 1),
        original_trajectories={
            "actor_a": [[round(orig_a.cx, 1), round(orig_a.cy, 1)]] + orig_path_a,
            "actor_b": [[round(orig_b.cx, 1), round(orig_b.cy, 1)]] + orig_path_b,
        },
        simulated_trajectories={
            "actor_a": [[round(sim_a.cx, 1), round(sim_a.cy, 1)]] + sim_path_a,
            "actor_b": [[round(sim_b.cx, 1), round(sim_b.cy, 1)]] + sim_path_b,
        },
    )

