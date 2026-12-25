"""Near-Miss incident intelligence, investigation, and emergency incident mode endpoints."""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from ..auth import require_role
from ..database import get_db
from ..models import NearMissIncident
from ..schemas import IncidentAcknowledgeRequest, NearMissIncidentOut


router = APIRouter(prefix="/api/incidents", tags=["incidents"])


@router.get("", response_model=List[NearMissIncidentOut])
def list_incidents(
    risk_level: Optional[str] = Query(default=None),
    interaction_type: Optional[str] = Query(default=None),
    camera_id: Optional[str] = Query(default=None),
    vru_only: bool = Query(default=False),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    q = db.query(NearMissIncident)
    if risk_level:
        q = q.filter(NearMissIncident.risk_level == risk_level.upper())
    if interaction_type:
        q = q.filter(NearMissIncident.interaction_type == interaction_type)
    if camera_id:
        q = q.filter(NearMissIncident.camera_id == camera_id)
    if vru_only:
        q = q.filter(NearMissIncident.vru_involved.is_(True))
    return q.order_by(NearMissIncident.timestamp.desc()).limit(limit).all()


@router.get("/{incident_id}", response_model=NearMissIncidentOut)
def get_incident(incident_id: str, db: Session = Depends(get_db)):
    inc = db.query(NearMissIncident).filter(NearMissIncident.incident_id == incident_id).first()
    if inc is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    return inc


@router.patch("/{incident_id}/acknowledge", response_model=NearMissIncidentOut)
def acknowledge_incident(
    incident_id: str,
    payload: IncidentAcknowledgeRequest,
    db: Session = Depends(get_db),
    _user: dict = Depends(require_role("operator", "authority")),
):
    inc = db.query(NearMissIncident).filter(NearMissIncident.incident_id == incident_id).first()
    if inc is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    inc.acknowledged = payload.acknowledged
    if payload.notes is not None:
        inc.notes = payload.notes
    db.commit()
    db.refresh(inc)
    return inc


@router.get("/{incident_id}/emergency-summary")
def emergency_incident_summary(incident_id: str, db: Session = Depends(get_db)):
    """Generates an operator-ready incident summary without claiming automated emergency dispatch."""
    inc = db.query(NearMissIncident).filter(NearMissIncident.incident_id == incident_id).first()
    if inc is None:
        raise HTTPException(status_code=404, detail="Incident not found")

    return {
        "incident_id": inc.incident_id,
        "severity": inc.risk_level,
        "peak_risk_score": inc.peak_risk_score,
        "location": {
            "name": inc.location_name,
            "road_segment": inc.road_segment,
            "latitude": inc.latitude,
            "longitude": inc.longitude,
            "camera_id": inc.camera_id,
        },
        "actors": f"{inc.primary_actor_class} (#{inc.primary_track_id}) vs {inc.secondary_actor_class} (#{inc.secondary_track_id})",
        "vru_involved": inc.vru_involved,
        "reasons": inc.reasons_json,
        "recommended_contacts": [
            {"label": "Local Traffic Control Desk", "channel": "Operator Escalation Queue (Manual)"},
            {"label": "Emergency Helplines (India)", "channel": "112 (Emergency) / 108 (Ambulance)"},
        ],
        "dispatch_notice": (
            "Advisory summary only: SURAKSHA AI does NOT automatically dispatch emergency services "
            "unless an external emergency gateway is explicitly integrated and authorized."
        ),
    }

