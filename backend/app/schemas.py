"""Pydantic v2 request and response schemas with strict validation."""

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field


RiskLevel = Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]
RoleType = Literal["viewer", "operator", "authority"]


class TokenRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=64)
    role: RoleType = "operator"


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: RoleType
    username: str


class CameraCreate(BaseModel):
    id: str = Field(..., pattern=r"^[a-zA-Z0-9_-]{2,64}$")
    name: str = Field(..., min_length=2, max_length=120)
    location_name: str = Field(..., min_length=2, max_length=160)
    road_segment: str = Field(..., min_length=2, max_length=120)
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    is_calibrated: bool = False
    pixels_per_meter: Optional[float] = Field(default=None, gt=1.0, le=500.0)
    fps: float = Field(default=15.0, ge=1.0, le=60.0)


class CameraUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    location_name: Optional[str] = Field(default=None, min_length=2, max_length=160)
    road_segment: Optional[str] = Field(default=None, min_length=2, max_length=120)
    status: Optional[Literal["active", "paused", "offline"]] = None
    is_calibrated: Optional[bool] = None
    pixels_per_meter: Optional[float] = Field(default=None, gt=1.0, le=500.0)
    fps: Optional[float] = Field(default=None, ge=1.0, le=60.0)


class CameraOut(BaseModel):
    id: str
    name: str
    location_name: str
    road_segment: str
    latitude: float
    longitude: float
    status: str
    is_calibrated: bool
    pixels_per_meter: Optional[float]
    fps: float
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TrackStateOut(BaseModel):
    track_id: int
    label: str
    raw_class_id: int
    confidence: float
    bbox: List[float]  # [x1, y1, x2, y2]
    center: List[float]
    velocity_px_s: List[float]
    speed_px_s: float
    speed_kmh_est: Optional[float] = None
    is_vru: bool
    vru_priority_note: Optional[str] = None
    trajectory_history: List[List[float]]
    predicted_path: List[List[float]]
    uncertainty_radii: List[float]


class CollisionPairRiskOut(BaseModel):
    pair_key: str
    track_a_id: int
    track_b_id: int
    label_a: str
    label_b: str
    vru_involved: bool
    risk_score: float
    risk_level: RiskLevel
    ttc_sec: Optional[float]
    ttc_is_calibrated: bool
    cpa_distance_px: float
    cpa_distance_m: Optional[float] = None
    closing_speed_px_s: float
    intersection_point: Optional[List[float]] = None
    reasons: List[str]
    factor_breakdown: Dict[str, float]
    warning_message: str


class FrameAnalysisOut(BaseModel):
    frame_index: int
    timestamp_sec: float
    inference_latency_ms: float
    detector_backend: str
    active_tracks: List[TrackStateOut]
    pair_risks: List[CollisionPairRiskOut]
    frame_risk_score: float
    frame_risk_level: RiskLevel
    active_alert_banner: str
    new_near_misses: List[str]
    annotated_image_b64: Optional[str] = None


class VideoAnalysisSummaryOut(BaseModel):
    session_id: str
    camera_id: str
    source_type: str
    source_name: str
    is_demo: bool
    detector_backend: str
    frames_processed: int
    total_road_users_detected: int
    unique_tracks: int
    peak_risk_score: float
    peak_risk_level: RiskLevel
    avg_latency_ms: float
    privacy_blur_applied: bool
    near_miss_count: int
    incident_ids: List[str]
    class_counts: Dict[str, int]
    timeline: List[Dict[str, Any]]
    key_frames: List[Dict[str, Any]]
    latest_frame: Optional[FrameAnalysisOut] = None


class NearMissIncidentOut(BaseModel):
    incident_id: str
    session_id: Optional[str]
    camera_id: str
    timestamp: datetime
    frame_index: int
    location_name: str
    road_segment: str
    latitude: float
    longitude: float
    interaction_type: str
    primary_actor_class: str
    secondary_actor_class: str
    primary_track_id: int
    secondary_track_id: int
    vru_involved: bool
    peak_risk_score: float
    risk_level: RiskLevel
    min_ttc_sec: Optional[float]
    ttc_is_calibrated: bool
    min_distance_px: float
    min_distance_m: Optional[float]
    closing_speed_px_s: float
    image_x_norm: float
    image_y_norm: float
    reasons_json: List[str]
    recommendations_json: List[str]
    actor_snapshot_json: Dict[str, Any]
    acknowledged: bool
    is_demo_event: bool
    notes: str

    model_config = ConfigDict(from_attributes=True)


class IncidentAcknowledgeRequest(BaseModel):
    acknowledged: bool = True
    notes: Optional[str] = Field(default=None, max_length=1000)


class ActorSimState(BaseModel):
    label: str = "motorcycle"
    x: float = 120.0
    y: float = 340.0
    vx: float = 160.0  # px/s
    vy: float = -15.0  # px/s
    width: float = 70.0
    height: float = 50.0


class WhatIfSimulationRequest(BaseModel):
    scenario_name: str = "Custom Counterfactual Scenario"
    actor_a: ActorSimState
    actor_b: ActorSimState = Field(
        default_factory=lambda: ActorSimState(
            label="person", x=420.0, y=420.0, vx=0.0, vy=-55.0, width=28.0, height=64.0
        )
    )
    pixels_per_meter: Optional[float] = Field(default=22.0, gt=1.0, le=500.0)
    # Interventions
    actor_a_speed_scale: float = Field(default=0.7, ge=0.1, le=2.0)
    actor_a_heading_delta_deg: float = Field(default=0.0, ge=-60.0, le=60.0)
    actor_b_timing_offset_sec: float = Field(default=0.0, ge=-3.0, le=3.0)
    early_warning_lead_sec: float = Field(default=0.0, ge=0.0, le=3.0)
    braking_deceleration_scale: float = Field(default=0.35, ge=0.0, le=0.9)


class WhatIfSimulationResponse(BaseModel):
    scenario_name: str
    is_simulation: bool = True
    disclaimer: str
    original_risk_score: float
    original_risk_level: RiskLevel
    original_ttc_sec: Optional[float]
    original_cpa_px: float
    original_reasons: List[str]
    simulated_risk_score: float
    simulated_risk_level: RiskLevel
    simulated_ttc_sec: Optional[float]
    simulated_cpa_px: float
    simulated_reasons: List[str]
    risk_reduction_pct: float
    original_trajectories: Dict[str, List[List[float]]]
    simulated_trajectories: Dict[str, List[List[float]]]


class SystemSettingsPayload(BaseModel):
    confidence_threshold: float = Field(default=0.35, ge=0.1, le=0.95)
    iou_threshold: float = Field(default=0.45, ge=0.1, le=0.9)
    privacy_blur_default: bool = False
    retain_raw_uploads: bool = False
    raw_retention_hours: int = Field(default=24, ge=1, le=720)
    audio_alerts_enabled: bool = True
    esp32_enabled: bool = False
    esp32_webhook_url: str = ""
    near_miss_risk_threshold: float = Field(default=60.0, ge=30.0, le=95.0)
