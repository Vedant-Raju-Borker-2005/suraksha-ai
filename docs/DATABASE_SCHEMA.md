# SURAKSHA AI — Database Schema

SQLAlchemy ORM supporting SQLite (`suraksha_ai.db`) out of the box for offline edge deployment and PostgreSQL via `DATABASE_URL` for centralized authority deployments.

```mermaid
erDiagram
  CAMERAS ||--o{ VIDEO_SESSIONS : "processes"
  CAMERAS ||--o{ NEAR_MISS_INCIDENTS : "captures"
  VIDEO_SESSIONS ||--o{ NEAR_MISS_INCIDENTS : "emits"

  CAMERAS {
    string id PK
    string name
    string location_name
    string road_segment
    float latitude
    float longitude
    string status
    bool is_calibrated
    float pixels_per_meter
    json homography_matrix
    float fps
    datetime created_at
  }

  VIDEO_SESSIONS {
    string id PK
    string camera_id FK
    string source_type
    string source_name
    bool is_demo
    string status
    int frames_processed
    int total_road_users_detected
    int unique_tracks
    float peak_risk_score
    string peak_risk_level
    float avg_latency_ms
    bool privacy_blur_applied
    json timeline_json
    json class_counts_json
    json snapshot_frames_json
    datetime created_at
  }

  NEAR_MISS_INCIDENTS {
    string incident_id PK
    string session_id FK
    string camera_id FK
    datetime timestamp
    int frame_index
    string location_name
    string road_segment
    float latitude
    float longitude
    string interaction_type
    string primary_actor_class
    string secondary_actor_class
    int primary_track_id
    int secondary_track_id
    bool vru_involved
    float peak_risk_score
    string risk_level
    float min_ttc_sec
    bool ttc_is_calibrated
    float min_distance_px
    float min_distance_m
    float closing_speed_px_s
    float image_x_norm
    float image_y_norm
    json reasons_json
    json recommendations_json
    json actor_snapshot_json
    bool acknowledged
    bool is_demo_event
    text notes
  }

  SYSTEM_SETTINGS {
    string key PK
    json value_json
    datetime updated_at
  }
```

