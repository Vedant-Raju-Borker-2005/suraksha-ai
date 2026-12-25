import type {
  Camera,
  NearMissIncident,
  OverviewAnalytics,
  SystemSettings,
  VideoAnalysisSummary,
  WhatIfSimulationResponse,
} from "../types";

const API_BASE = "";

function getHeaders(extra: Record<string, string> = {}): Record<string, string> {
  const token = localStorage.getItem("suraksha_token");
  return {
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...extra,
  };
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: getHeaders(init?.headers as Record<string, string>),
  });
  if (!res.ok) {
    const errText = await res.text();
    throw new Error(errText || `HTTP ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => request<{ status: string; model_ready: boolean; offline_capable: boolean; mode: string }>("/api/health"),

  loginDemoToken: (username: string, role: "viewer" | "operator" | "authority") =>
    request<{ access_token: string; role: string; username: string }>("/api/auth/token", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, role }),
    }),

  getOverview: () => request<OverviewAnalytics>("/api/analytics/overview"),

  getHeatmap: () =>
    request<{
      cols: number;
      rows: number;
      cells: Array<{ row: number; col: number; count: number; intensity: number; risk_sum: number }>;
      geo_points: Array<{
        incident_id: string;
        lat: number;
        lng: number;
        weight: number;
        risk_level: string;
        interaction_type: string;
      }>;
    }>("/api/analytics/heatmap"),

  getBlackSpots: () => request<{ black_spots: OverviewAnalytics["black_spots"] }>("/api/analytics/blackspots"),

  getCameras: () => request<Camera[]>("/api/cameras"),

  createCamera: (payload: Partial<Camera> & { id: string }) =>
    request<Camera>("/api/cameras", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),

  updateCamera: (id: string, payload: Partial<Camera>) =>
    request<Camera>(`/api/cameras/${encodeURIComponent(id)}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),

  listDemos: () =>
    request<{
      scenarios: Array<{
        id: string;
        title: string;
        description: string;
        camera_id: string;
        filename: string;
        available: boolean;
      }>;
    }>("/api/video/demos"),

  runDemo: (scenarioId: string, cameraId?: string, privacyBlur?: boolean) => {
    const params = new URLSearchParams();
    if (cameraId) params.set("camera_id", cameraId);
    if (privacyBlur !== undefined) params.set("privacy_blur", String(privacyBlur));
    const q = params.toString() ? `?${params.toString()}` : "";
    return request<VideoAnalysisSummary>(`/api/video/demo/${encodeURIComponent(scenarioId)}${q}`, {
      method: "POST",
    });
  },

  uploadVideo: (file: File, cameraId: string, privacyBlur: boolean) => {
    const fd = new FormData();
    fd.append("file", file);
    fd.append("camera_id", cameraId);
    fd.append("privacy_blur", String(privacyBlur));
    return request<VideoAnalysisSummary>("/api/video/upload", {
      method: "POST",
      body: fd,
    });
  },

  getSession: (sessionId: string) => request<VideoAnalysisSummary>(`/api/video/sessions/${encodeURIComponent(sessionId)}`),

  getIncidents: (filters?: { risk_level?: string; interaction_type?: string; vru_only?: boolean }) => {
    const params = new URLSearchParams();
    if (filters?.risk_level) params.set("risk_level", filters.risk_level);
    if (filters?.interaction_type) params.set("interaction_type", filters.interaction_type);
    if (filters?.vru_only) params.set("vru_only", "true");
    const q = params.toString() ? `?${params.toString()}` : "";
    return request<NearMissIncident[]>(`/api/incidents${q}`);
  },

  acknowledgeIncident: (incidentId: string, acknowledged: boolean, notes?: string) =>
    request<NearMissIncident>(`/api/incidents/${encodeURIComponent(incidentId)}/acknowledge`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ acknowledged, notes }),
    }),

  getEmergencySummary: (incidentId: string) =>
    request<{
      incident_id: string;
      severity: string;
      peak_risk_score: number;
      location: { name: string; road_segment: string; latitude: number; longitude: number; camera_id: string };
      actors: string;
      vru_involved: boolean;
      reasons: string[];
      recommended_contacts: Array<{ label: string; channel: string }>;
      dispatch_notice: string;
    }>(`/api/incidents/${encodeURIComponent(incidentId)}/emergency-summary`),

  getSimulatorPresets: () =>
    request<{
      presets: Array<{
        id: string;
        name: string;
        description: string;
        actor_a: { label: string; x: number; y: number; vx: number; vy: number; width: number; height: number };
        actor_b: { label: string; x: number; y: number; vx: number; vy: number; width: number; height: number };
        pixels_per_meter: number;
        from_incident?: boolean;
      }>;
    }>("/api/simulator/presets"),

  runSimulation: (payload: unknown) =>
    request<WhatIfSimulationResponse>("/api/simulator/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),

  getSettings: () => request<SystemSettings>("/api/settings"),

  updateSettings: (payload: SystemSettings) =>
    request<SystemSettings>("/api/settings", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),

  testHardware: (riskLevel: string) =>
    request<{ enabled: boolean; dispatched: boolean; mode?: string; detail?: string; signal: Record<string, unknown> }>(
      `/api/settings/hardware/test?risk_level=${encodeURIComponent(riskLevel)}`,
      { method: "POST" }
    ),

  purgeUploads: () => request<{ purged_files: number }>("/api/settings/privacy/purge-uploads", { method: "POST" }),

  resetDemoRecords: () =>
    request<{ deleted_demo_incidents: number; deleted_demo_sessions: number }>("/api/settings/data/reset-demo", {
      method: "POST",
    }),

  getEvaluationReport: () => request<{ available: boolean; report?: Record<string, unknown>; message?: string }>("/api/settings/evaluation"),
};

