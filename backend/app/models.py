"""Relational database models for SURAKSHA AI."""

from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import relationship
from .database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Camera(Base):
    __tablename__ = "cameras"

    id = Column(String(64), primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    location_name = Column(String(160), nullable=False)
    road_segment = Column(String(120), nullable=False, index=True)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    status = Column(String(32), default="active")
    is_calibrated = Column(Boolean, default=False)
    pixels_per_meter = Column(Float, nullable=True)  # Optional ground-plane calibration scale
    homography_matrix = Column(JSON, nullable=True)  # Optional 3x3 calibration matrix
    fps = Column(Float, default=15.0)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    sessions = relationship("VideoSession", back_populates="camera", cascade="all, delete-orphan")
    incidents = relationship("NearMissIncident", back_populates="camera", cascade="all, delete-orphan")


class VideoSession(Base):
    __tablename__ = "video_sessions"

    id = Column(String(64), primary_key=True, index=True)
    camera_id = Column(String(64), ForeignKey("cameras.id"), nullable=False, index=True)
    source_type = Column(String(32), nullable=False)  # upload | demo | webcam
    source_name = Column(String(255), nullable=False)
    is_demo = Column(Boolean, default=False)
    status = Column(String(32), default="completed")
    frames_processed = Column(Integer, default=0)
    total_road_users_detected = Column(Integer, default=0)
    unique_tracks = Column(Integer, default=0)
    peak_risk_score = Column(Float, default=0.0)
    peak_risk_level = Column(String(16), default="LOW")
    avg_latency_ms = Column(Float, default=0.0)
    privacy_blur_applied = Column(Boolean, default=False)
    timeline_json = Column(JSON, default=list)
    class_counts_json = Column(JSON, default=dict)
    snapshot_frames_json = Column(JSON, default=list)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    camera = relationship("Camera", back_populates="sessions")
    incidents = relationship("NearMissIncident", back_populates="session", cascade="all, delete-orphan")


class NearMissIncident(Base):
    __tablename__ = "near_miss_incidents"

    incident_id = Column(String(64), primary_key=True, index=True)
    session_id = Column(String(64), ForeignKey("video_sessions.id"), nullable=True, index=True)
    camera_id = Column(String(64), ForeignKey("cameras.id"), nullable=False, index=True)
    timestamp = Column(DateTime(timezone=True), default=utcnow, index=True)
    frame_index = Column(Integer, default=0)
    location_name = Column(String(160), nullable=False)
    road_segment = Column(String(120), nullable=False, index=True)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    interaction_type = Column(String(64), nullable=False, index=True)
    primary_actor_class = Column(String(32), nullable=False)
    secondary_actor_class = Column(String(32), nullable=False)
    primary_track_id = Column(Integer, nullable=False)
    secondary_track_id = Column(Integer, nullable=False)
    vru_involved = Column(Boolean, default=True)
    peak_risk_score = Column(Float, nullable=False)
    risk_level = Column(String(16), nullable=False, index=True)  # HIGH | CRITICAL | MEDIUM
    min_ttc_sec = Column(Float, nullable=True)
    ttc_is_calibrated = Column(Boolean, default=False)
    min_distance_px = Column(Float, nullable=False)
    min_distance_m = Column(Float, nullable=True)
    closing_speed_px_s = Column(Float, nullable=False)
    image_x_norm = Column(Float, nullable=False)  # 0..1 for spatial camera heatmap
    image_y_norm = Column(Float, nullable=False)  # 0..1 for spatial camera heatmap
    reasons_json = Column(JSON, default=list)
    recommendations_json = Column(JSON, default=list)
    actor_snapshot_json = Column(JSON, default=dict)  # Used to seed What-If Simulator directly
    acknowledged = Column(Boolean, default=False)
    is_demo_event = Column(Boolean, default=False)
    notes = Column(Text, default="")

    camera = relationship("Camera", back_populates="incidents")
    session = relationship("VideoSession", back_populates="incidents")


class SystemSetting(Base):
    __tablename__ = "system_settings"

    key = Column(String(64), primary_key=True)
    value_json = Column(JSON, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

