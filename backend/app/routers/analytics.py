"""Analytics, Spatial/Geo Heatmaps, Black Spot Discovery, and Authority Dashboard API."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..ai.near_miss import discover_black_spots
from ..database import get_db
from ..models import NearMissIncident
from ..services.analytics import compute_overview_analytics, compute_spatial_heatmap


router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/overview")
def analytics_overview(db: Session = Depends(get_db)):
    return compute_overview_analytics(db)


@router.get("/heatmap")
def analytics_heatmap(db: Session = Depends(get_db)):
    return compute_spatial_heatmap(db)


@router.get("/blackspots")
def analytics_blackspots(db: Session = Depends(get_db)):
    incidents = db.query(NearMissIncident).all()
    return {"black_spots": discover_black_spots(incidents)}

