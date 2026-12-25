"""What-If Counterfactual Collision Simulator router."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..ai.simulator import run_what_if_simulation
from ..database import get_db
from ..models import NearMissIncident
from ..schemas import WhatIfSimulationRequest, WhatIfSimulationResponse


router = APIRouter(prefix="/api/simulator", tags=["simulator"])


@router.get("/presets")
def get_simulator_presets(db: Session = Depends(get_db)):
    """Return presets from recorded incidents plus canonical Indian road VRU scenarios."""
    presets = [
        {
            "id": "motorcycle-pedestrian-crossing",
            "name": "Motorcycle Approaching Crossing Pedestrian",
            "description": "Two-wheeler travelling toward an active pedestrian crosswalk.",
            "actor_a": {"label": "motorcycle", "x": 140.0, "y": 320.0, "vx": 165.0, "vy": -8.0, "width": 78.0, "height": 58.0},
            "actor_b": {"label": "person", "x": 430.0, "y": 410.0, "vx": 0.0, "vy": -58.0, "width": 32.0, "height": 74.0},
            "pixels_per_meter": 22.0,
        },
        {
            "id": "car-scooter-cutin",
            "name": "Scooter Blind-Spot Cut-In Before Car",
            "description": "Scooter merging diagonally across an approaching passenger car lane.",
            "actor_a": {"label": "car", "x": 110.0, "y": 290.0, "vx": 185.0, "vy": 0.0, "width": 115.0, "height": 64.0},
            "actor_b": {"label": "scooter", "x": 360.0, "y": 395.0, "vx": 42.0, "vy": -68.0, "width": 54.0, "height": 60.0},
            "pixels_per_meter": 22.0,
        },
        {
            "id": "bus-cyclist-squeeze",
            "name": "Bus Overtaking Cyclist Near Curb",
            "description": "Heavy bus closing laterally and longitudinally on a cyclist.",
            "actor_a": {"label": "bus", "x": 95.0, "y": 270.0, "vx": 175.0, "vy": 14.0, "width": 160.0, "height": 90.0},
            "actor_b": {"label": "bicycle", "x": 390.0, "y": 300.0, "vx": 45.0, "vy": 0.0, "width": 50.0, "height": 56.0},
            "pixels_per_meter": 20.0,
        },
    ]

    recent = (
        db.query(NearMissIncident)
        .order_by(NearMissIncident.timestamp.desc())
        .limit(5)
        .all()
    )
    for inc in recent:
        snap = inc.actor_snapshot_json or {}
        if "actor_a" in snap and "actor_b" in snap:
            presets.insert(
                0,
                {
                    "id": f"incident-{inc.incident_id}",
                    "name": f"Recorded {inc.incident_id}: {inc.primary_actor_class} vs {inc.secondary_actor_class}",
                    "description": f"Captured at {inc.location_name} (Peak Risk {inc.peak_risk_score})",
                    "actor_a": snap["actor_a"],
                    "actor_b": snap["actor_b"],
                    "pixels_per_meter": snap.get("pixels_per_meter") or 22.0,
                    "from_incident": True,
                },
            )

    return {"presets": presets}


@router.post("/run", response_model=WhatIfSimulationResponse)
def execute_what_if(req: WhatIfSimulationRequest):
    return run_what_if_simulation(req)

