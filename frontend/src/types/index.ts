export type RiskLevel = "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";

export interface Camera {
  id: string;
  name: string;
  location_name: string;
  road_segment: string;
  latitude: number;
  longitude: number;
  status: string;
  is_calibrated: boolean;
  pixels_per_meter: number | null;
  fps: number;
  created_at: string;
}

export interface TrackState {
  track_id: number;
  label: string;
  raw_class_id: number;
  confidence: number;
  bbox: number[];
  center: number[];
  velocity_px_s: number[];
  speed_px_s: number;
  speed_kmh_est: number | null;
  is_vru: boolean;
  vru_priority_note: string | null;
  trajectory_history: number[][];
  predicted_path: number[][];
  uncertainty_radii: number[];
}

export interface CollisionPairRisk {
  pair_key: string;
  track_a_id: number;
  track_b_id: number;
  label_a: string;
  label_b: string;
  vru_involved: boolean;
  risk_score: number;
  risk_level: RiskLevel;
  ttc_sec: number | null;
  ttc_is_calibrated: boolean;
  cpa_distance_px: number;
  cpa_distance_m: number | null;
  closing_speed_px_s: number;
  intersection_point: number[] | null;
  reasons: string[];
  factor_breakdown: Record<string, number>;
  warning_message: string;
}

export interface FrameAnalysis {
  frame_index: number;
  timestamp_sec: number;
  inference_latency_ms: number;
  detector_backend: string;
  active_tracks: TrackState[];
  pair_risks: CollisionPairRisk[];
  frame_risk_score: number;
  frame_risk_level: RiskLevel;
  active_alert_banner: string;
  new_near_misses: string[];
  annotated_image_b64: string | null;
}

export interface KeyFrameSnapshot {
  frame_index: number;
  timestamp_sec: number;
  risk_score: number;
  risk_level: RiskLevel;
  active_alert_banner: string;
  active_tracks: TrackState[];
  pair_risks: CollisionPairRisk[];
  image_b64: string;
}

export interface VideoAnalysisSummary {
  session_id: string;
  camera_id: string;
  source_type: string;
  source_name: string;
  is_demo: boolean;
  detector_backend: string;
  frames_processed: number;
  total_road_users_detected: number;
  unique_tracks: number;
  peak_risk_score: number;
  peak_risk_level: RiskLevel;
  avg_latency_ms: number;
  privacy_blur_applied: boolean;
  near_miss_count: number;
  incident_ids: string[];
  class_counts: Record<string, number>;
  timeline: Array<{
    frame_index: number;
    timestamp_sec: number;
    risk_score: number;
    risk_level: RiskLevel;
    active_actors: number;
    latency_ms: number;
  }>;
  key_frames: KeyFrameSnapshot[];
  latest_frame: FrameAnalysis | null;
}

export interface NearMissIncident {
  incident_id: string;
  session_id: string | null;
  camera_id: string;
  timestamp: string;
  frame_index: number;
  location_name: string;
  road_segment: string;
  latitude: number;
  longitude: number;
  interaction_type: string;
  primary_actor_class: string;
  secondary_actor_class: string;
  primary_track_id: number;
  secondary_track_id: number;
  vru_involved: boolean;
  peak_risk_score: number;
  risk_level: RiskLevel;
  min_ttc_sec: number | null;
  ttc_is_calibrated: boolean;
  min_distance_px: number;
  min_distance_m: number | null;
  closing_speed_px_s: number;
  image_x_norm: number;
  image_y_norm: number;
  reasons_json: string[];
  recommendations_json: string[];
  actor_snapshot_json: Record<string, unknown>;
  acknowledged: boolean;
  is_demo_event: boolean;
  notes: string;
}

export interface BlackSpot {
  black_spot_id: string;
  road_segment: string;
  location_name: string;
  latitude: number;
  longitude: number;
  incident_count: number;
  critical_count: number;
  high_count: number;
  avg_risk_score: number;
  severity_index: number;
  dominant_interaction: string;
  recommended_action: string;
}

export interface OverviewAnalytics {
  total_cameras: number;
  active_cameras: number;
  sessions_processed: number;
  total_road_users_detected: number;
  total_unique_tracks: number;
  total_near_misses: number;
  critical_events: number;
  high_events: number;
  vru_incidents: number;
  vru_share_pct: number;
  avg_inference_latency_ms: number;
  interaction_breakdown: Array<{ type: string; count: number }>;
  risk_level_breakdown: Array<{ level: RiskLevel; count: number }>;
  class_distribution: Array<{ label: string; count: number }>;
  hourly_trends: Array<{ hour: string; incidents: number; critical: number }>;
  black_spots: BlackSpot[];
  segment_safety_scores: Array<{
    road_segment: string;
    camera_id: string;
    safety_score: number;
    incident_count: number;
    dominant_risk_pattern: string;
    recommendations: string[];
  }>;
  recent_sessions: Array<{
    session_id: string;
    camera_id: string;
    source_type: string;
    source_name: string;
    is_demo: boolean;
    frames_processed: number;
    unique_tracks: number;
    peak_risk_score: number;
    peak_risk_level: RiskLevel;
    avg_latency_ms: number;
    created_at: string | null;
  }>;
}

export interface ActorSimState {
  label: string;
  x: number;
  y: number;
  vx: number;
  vy: number;
  width: number;
  height: number;
}

export interface WhatIfSimulationResponse {
  scenario_name: string;
  is_simulation: boolean;
  disclaimer: string;
  original_risk_score: number;
  original_risk_level: RiskLevel;
  original_ttc_sec: number | null;
  original_cpa_px: number;
  original_reasons: string[];
  simulated_risk_score: number;
  simulated_risk_level: RiskLevel;
  simulated_ttc_sec: number | null;
  simulated_cpa_px: number;
  simulated_reasons: string[];
  risk_reduction_pct: number;
  original_trajectories: Record<string, number[][]>;
  simulated_trajectories: Record<string, number[][]>;
}

export interface SystemSettings {
  confidence_threshold: number;
  iou_threshold: number;
  privacy_blur_default: boolean;
  retain_raw_uploads: boolean;
  raw_retention_hours: number;
  audio_alerts_enabled: boolean;
  esp32_enabled: boolean;
  esp32_webhook_url: string;
  near_miss_risk_threshold: number;
}

