import { createContext, useContext, useState, useCallback, useEffect } from "react";
import type { ReactNode } from "react";
import { api } from "../services/api";
import type { Camera, OverviewAnalytics, SystemSettings, VideoAnalysisSummary } from "../types";

interface AppContextValue {
  overview: OverviewAnalytics | null;
  cameras: Camera[];
  settings: SystemSettings | null;
  latestSession: VideoAnalysisSummary | null;
  setLatestSession: (s: VideoAnalysisSummary | null) => void;
  audioEnabled: boolean;
  setAudioEnabled: (v: boolean) => void;
  role: "viewer" | "operator" | "authority";
  switchRole: (role: "viewer" | "operator" | "authority") => Promise<void>;
  refreshAll: () => Promise<void>;
}

const AppContext = createContext<AppContextValue | null>(null);

export function AppProvider({ children }: { children: ReactNode }) {
  const [overview, setOverview] = useState<OverviewAnalytics | null>(null);
  const [cameras, setCameras] = useState<Camera[]>([]);
  const [settings, setSettings] = useState<SystemSettings | null>(null);
  const [latestSession, setLatestSession] = useState<VideoAnalysisSummary | null>(null);
  const [audioEnabled, setAudioEnabled] = useState(true);
  const [role, setRole] = useState<"viewer" | "operator" | "authority">("authority");

  const refreshAll = useCallback(async () => {
    try {
      const [ov, cams, cfg] = await Promise.all([api.getOverview(), api.getCameras(), api.getSettings()]);
      setOverview(ov);
      setCameras(cams);
      setSettings(cfg);
      setAudioEnabled(cfg.audio_alerts_enabled);
    } catch {
      // Backend might still be booting
    }
  }, []);

  const switchRole = useCallback(async (nextRole: "viewer" | "operator" | "authority") => {
    const tok = await api.loginDemoToken(`suraksha-${nextRole}`, nextRole);
    localStorage.setItem("suraksha_token", tok.access_token);
    setRole(nextRole);
  }, []);

  useEffect(() => {
    void refreshAll();
  }, [refreshAll]);

  return (
    <AppContext.Provider
      value={{
        overview,
        cameras,
        settings,
        latestSession,
        setLatestSession,
        audioEnabled,
        setAudioEnabled,
        role,
        switchRole,
        refreshAll,
      }}
    >
      {children}
    </AppContext.Provider>
  );
}

export function useApp() {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error("useApp must be used inside AppProvider");
  return ctx;
}

