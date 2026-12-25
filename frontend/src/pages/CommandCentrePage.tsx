import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { Camera as CameraIcon, EyeOff, FileVideo, Play, Square, Upload } from "lucide-react";
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../services/api";
import { useApp } from "../context/AppContext";
import type { FrameAnalysis, VideoAnalysisSummary } from "../types";
import { playRiskAlertSound } from "../utils/sound";
import { RiskTrafficLight } from "../components/RiskTrafficLight";
import { ExplainableAlertCard } from "../components/ExplainableAlertCard";

export function CommandCentrePage() {
  const { cameras, latestSession, setLatestSession, audioEnabled, refreshAll, settings } = useApp();
  const [selectedCamera, setSelectedCamera] = useState("CAM-BLR-01");
  const [privacyBlur, setPrivacyBlur] = useState(false);
  const [demos, setDemos] = useState<
    Array<{ id: string; title: string; description: string; camera_id: string; available: boolean }>
  >([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [frameCursor, setFrameCursor] = useState(0);
  const [playing, setPlaying] = useState(false);

  const [webcamActive, setWebcamActive] = useState(false);
  const [liveFrame, setLiveFrame] = useState<FrameAnalysis | null>(null);
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const timerRef = useRef<number | null>(null);

  useEffect(() => {
    if (settings) setPrivacyBlur(settings.privacy_blur_default);
  }, [settings]);

  useEffect(() => {
    api.listDemos().then((d) => setDemos(d.scenarios)).catch(() => {});
  }, []);

  useEffect(() => {
    if (!playing || !latestSession || latestSession.key_frames.length === 0) return;
    const id = window.setInterval(() => {
      setFrameCursor((prev) => {
        const next = prev + 1;
        if (next >= latestSession.key_frames.length) {
          setPlaying(false);
          return prev;
        }
        return next;
      });
    }, 240);
    return () => window.clearInterval(id);
  }, [playing, latestSession]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (!latestSession || latestSession.key_frames.length === 0) return;
      const tag = (e.target as HTMLElement)?.tagName;
      if (tag === "INPUT" || tag === "SELECT" || tag === "TEXTAREA") return;
      if (e.code === "Space") {
        e.preventDefault();
        setPlaying((p) => !p);
      } else if (e.code === "ArrowRight") {
        setPlaying(false);
        setFrameCursor((c) => Math.min(latestSession.key_frames.length - 1, c + 1));
      } else if (e.code === "ArrowLeft") {
        setPlaying(false);
        setFrameCursor((c) => Math.max(0, c - 1));
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [latestSession]);

  useEffect(() => {
    if (liveFrame) {
      playRiskAlertSound(liveFrame.frame_risk_level, audioEnabled);
    } else if (latestSession && latestSession.key_frames[frameCursor]) {
      playRiskAlertSound(latestSession.key_frames[frameCursor].risk_level, audioEnabled);
    }
  }, [frameCursor, liveFrame, latestSession, audioEnabled]);

  const stopWebcam = () => {
    if (timerRef.current) window.clearInterval(timerRef.current);
    timerRef.current = null;
    wsRef.current?.close();
    wsRef.current = null;
    streamRef.current?.getTracks().forEach((t) => t.stop());
    streamRef.current = null;
    setWebcamActive(false);
  };

  useEffect(() => () => stopWebcam(), []);

  const startWebcam = async () => {
    setError(null);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: { width: 640, height: 480 } });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play();
      }
      const proto = window.location.protocol === "https:" ? "wss" : "ws";
      const ws = new WebSocket(`${proto}://${window.location.host}/api/video/ws/live`);
      wsRef.current = ws;

      ws.onmessage = (evt) => {
        const parsed = JSON.parse(evt.data) as FrameAnalysis;
        if (!("error" in parsed)) setLiveFrame(parsed);
      };
      ws.onopen = () => {
        setWebcamActive(true);
        timerRef.current = window.setInterval(() => {
          if (!videoRef.current || !canvasRef.current || ws.readyState !== WebSocket.OPEN) return;
          const ctx = canvasRef.current.getContext("2d");
          if (!ctx) return;
          canvasRef.current.width = 640;
          canvasRef.current.height = 360;
          ctx.drawImage(videoRef.current, 0, 0, 640, 360);
          const b64 = canvasRef.current.toDataURL("image/jpeg", 0.72);
          ws.send(JSON.stringify({ camera_id: selectedCamera, privacy_blur: privacyBlur, image_b64: b64, dt: 0.25 }));
        }, 260);
      };
      ws.onerror = () =>
        setError("Live WebSocket connection failed. Verify the FastAPI server is running on port 8000 and retry.");
    } catch (err) {
      setError(`Webcam access failed: ${err instanceof Error ? err.message : String(err)}. Check camera permissions.`);
    }
  };

  const handleRunDemo = async (scenarioId: string) => {
    stopWebcam();
    setLiveFrame(null);
    setLoading(true);
    setError(null);
    try {
      const res: VideoAnalysisSummary = await api.runDemo(scenarioId, selectedCamera, privacyBlur);
      setLatestSession(res);
      setFrameCursor(0);
      setPlaying(true);
      await refreshAll();
    } catch (err) {
      setError(
        `Unable to process sample clip: ${err instanceof Error ? err.message : "Backend request failed"}. Verify uvicorn is active.`
      );
    } finally {
      setLoading(false);
    }
  };

  const handleUpload = async (file: File | undefined) => {
    if (!file) return;
    stopWebcam();
    setLiveFrame(null);
    setLoading(true);
    setError(null);
    try {
      const res = await api.uploadVideo(file, selectedCamera, privacyBlur);
      setLatestSession(res);
      setFrameCursor(0);
      setPlaying(true);
      await refreshAll();
    } catch (err) {
      setError(`Upload failed: ${err instanceof Error ? err.message : "Check file format (.mp4/.avi/.mov) and size."}`);
    } finally {
      setLoading(false);
    }
  };

  const activeSnapshot = latestSession?.key_frames[frameCursor];
  const currentRiskScore = liveFrame ? liveFrame.frame_risk_score : activeSnapshot?.risk_score ?? 0;
  const currentRiskLevel = liveFrame ? liveFrame.frame_risk_level : activeSnapshot?.risk_level ?? "LOW";
  const currentBanner = liveFrame
    ? liveFrame.active_alert_banner
    : activeSnapshot?.active_alert_banner ?? "Select a sample feed, upload footage, or start webcam";
  const currentPairs = liveFrame ? liveFrame.pair_risks : activeSnapshot?.pair_risks ?? [];
  const currentImage = liveFrame?.annotated_image_b64 ?? activeSnapshot?.image_b64 ?? null;

  return (
    <div className="space-y-5">
      {/* Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-4 pb-3 border-b border-[var(--border-subtle)]">
        <div>
          <h1 className="text-xl font-semibold text-[var(--text-primary)]">Command Centre</h1>
          <p className="text-xs text-[var(--text-secondary)] mt-0.5">
            Real-time YOLOv8n ONNX detection, Kalman ByteTracking, and predictive CPA risk scoring.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            aria-label="Select Camera Feed"
            value={selectedCamera}
            onChange={(e) => setSelectedCamera(e.target.value)}
            className="bg-[var(--bg-surface)] border border-[var(--border-subtle)] rounded-md px-2.5 py-1.5 text-xs text-[var(--text-primary)]"
          >
            {cameras.map((c) => (
              <option key={c.id} value={c.id}>
                {c.id} — {c.name}
              </option>
            ))}
          </select>

          <button
            type="button"
            onClick={() => setPrivacyBlur(!privacyBlur)}
            className={`btn-press inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium border ${
              privacyBlur
                ? "bg-[var(--accent-primary-soft)] border-[#2563EB]/40 text-white"
                : "bg-[var(--bg-surface)] border-[var(--border-subtle)] text-[var(--text-secondary)]"
            }`}
          >
            <EyeOff className="w-3.5 h-3.5" />
            Privacy blur: {privacyBlur ? "On" : "Off"}
          </button>

          <label className="btn-press inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md bg-[var(--accent-primary)] hover:bg-[var(--accent-primary-hover)] text-white text-xs font-medium cursor-pointer">
            <Upload className="w-3.5 h-3.5" />
            Upload video
            <input
              type="file"
              accept=".mp4,.avi,.mov,.mkv,.webm"
              className="hidden"
              onChange={(e) => void handleUpload(e.target.files?.[0])}
            />
          </label>

          {!webcamActive ? (
            <button
              type="button"
              onClick={() => void startWebcam()}
              className="btn-press inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md bg-[var(--bg-surface)] hover:border-[var(--border-hover)] border border-[var(--border-subtle)] text-xs font-medium text-[var(--text-primary)]"
            >
              <CameraIcon className="w-3.5 h-3.5 text-[var(--text-muted)]" />
              Start webcam
            </button>
          ) : (
            <button
              type="button"
              onClick={stopWebcam}
              className="btn-press inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md bg-[var(--risk-crit)] text-white text-xs font-medium"
            >
              <Square className="w-3.5 h-3.5" />
              Stop webcam
            </button>
          )}
        </div>
      </div>

      {/* Sample Scenarios Strip */}
      <div className="surface-panel rounded-lg overflow-hidden">
        <div className="px-4 py-2.5 border-b border-[var(--border-subtle)] flex flex-wrap items-center justify-between gap-2 bg-[var(--bg-inset)]">
          <span className="text-xs font-medium text-[var(--text-secondary)] flex items-center gap-2">
            <FileVideo className="w-3.5 h-3.5 text-[var(--accent-sky)]" />
            Sample scenario clips (live CPU inference)
          </span>
          <span className="text-[11px] text-[var(--text-muted)]">Select any clip to run full pipeline</span>
        </div>
        <div className="grid md:grid-cols-3 divide-y md:divide-y-0 md:divide-x divide-[var(--border-subtle)]">
          {demos.map((d) => {
            const thumb =
              d.id === "motorcycle_pedestrian_nearmiss"
                ? "/images/scene-crosswalk.jpg"
                : d.id === "two_wheeler_cut_in"
                ? "/images/hero-junction.jpg"
                : "/images/scene-corridor.jpg";
            return (
              <button
                key={d.id}
                type="button"
                disabled={loading || !d.available}
                onClick={() => void handleRunDemo(d.id)}
                className="group text-left p-3 hover:bg-[var(--bg-elevated)]/60 transition-colors disabled:opacity-50 flex items-center gap-3"
              >
                <div className="relative w-20 h-14 rounded-md overflow-hidden shrink-0 border border-[var(--border-subtle)] bg-[#0A0A0A]">
                  <img src={thumb} alt={d.title} className="w-full h-full object-cover img-zoom-hover" />
                </div>
                <div className="min-w-0 flex-1">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-semibold text-[var(--text-primary)] truncate">{d.title}</span>
                    <Play className="w-3.5 h-3.5 text-[var(--accent-sky)] shrink-0" />
                  </div>
                  <p className="text-[11px] text-[var(--text-secondary)] mt-1 line-clamp-2">{d.description}</p>
                </div>
              </button>
            );
          })}
        </div>
      </div>

      {error && (
        <div className="rounded-md border border-[#EF4444]/40 bg-[#EF4444]/10 px-4 py-2.5 text-xs text-[#FCA5A5]">
          {error}
        </div>
      )}

      <video ref={videoRef} className="hidden" muted playsInline />
      <canvas ref={canvasRef} className="hidden" />

      {/* Primary Viewport + Telemetry Dock */}
      <div className="grid lg:grid-cols-[minmax(0,2fr)_minmax(0,1fr)] gap-5 items-start">
        <div className="surface-panel rounded-lg overflow-hidden">
          <div className="px-4 py-2.5 border-b border-[var(--border-subtle)] flex flex-wrap items-center justify-between gap-2 text-xs">
            <span className="font-mono text-[var(--text-secondary)] tnum">
              {webcamActive
                ? `WEBCAM LIVE • Frame #${liveFrame?.frame_index ?? 0}`
                : latestSession
                ? `${latestSession.source_name} • ${latestSession.detector_backend}`
                : "No video stream loaded"}
            </span>
            {latestSession && !webcamActive && (
              <span className="font-mono text-[var(--accent-sky)] tnum">
                {latestSession.avg_latency_ms} ms avg | {latestSession.unique_tracks} tracks
              </span>
            )}
          </div>

          <div className="aspect-video w-full bg-[var(--bg-inset)] flex items-center justify-center overflow-hidden">
            {loading ? (
              <div className="text-center space-y-2">
                <div className="w-6 h-6 border-2 border-[var(--accent-primary)] border-t-transparent rounded-full animate-spin mx-auto" />
                <div className="text-xs text-[var(--text-secondary)] font-mono">
                  Running YOLOv8n ONNX + Predictive Collision Engine...
                </div>
              </div>
            ) : currentImage ? (
              <img
                src={`data:image/jpeg;base64,${currentImage}`}
                alt="Annotated traffic stream"
                className="w-full h-full object-contain"
              />
            ) : (
              <div className="text-center p-6 text-[var(--text-muted)] text-xs max-w-md">
                Choose a sample scenario above, upload an MP4/AVI traffic recording, or start live webcam streaming to
                inspect detections, trajectories, and near-miss events.
              </div>
            )}
          </div>

          {latestSession && !webcamActive && latestSession.key_frames.length > 0 && (
            <div className="px-4 py-2.5 border-t border-[var(--border-subtle)] bg-[var(--bg-inset)] flex flex-wrap items-center gap-3">
              <button
                type="button"
                onClick={() => setPlaying(!playing)}
                className="btn-press px-2.5 py-1 rounded bg-[var(--bg-elevated)] border border-[var(--border-subtle)] text-xs font-medium text-[var(--text-primary)] inline-flex items-center gap-1.5"
              >
                <span>{playing ? "Pause" : "Play"}</span>
                <kbd className="kbd-chip hidden sm:inline">Space</kbd>
              </button>
              <input
                aria-label="Frame scrubber"
                type="range"
                min={0}
                max={latestSession.key_frames.length - 1}
                value={frameCursor}
                onChange={(e) => {
                  setPlaying(false);
                  setFrameCursor(Number(e.target.value));
                }}
                className="flex-1 accent-[#2563EB]"
              />
              <span className="text-xs font-mono text-[var(--text-secondary)] tnum">
                Frame {activeSnapshot?.frame_index ?? 0} ({activeSnapshot?.timestamp_sec ?? 0}s)
              </span>
            </div>
          )}
        </div>

        <div className="space-y-4">
          <RiskTrafficLight level={currentRiskLevel} score={currentRiskScore} banner={currentBanner} />

          <div className="surface-panel rounded-lg overflow-hidden">
            <div className="px-4 py-2.5 border-b border-[var(--border-subtle)] text-xs font-medium text-[var(--text-secondary)]">
              Session telemetry
            </div>
            <div className="grid grid-cols-2 divide-x divide-y divide-[var(--border-subtle)] text-xs">
              <div className="p-3">
                <div className="text-[var(--text-muted)]">Inference latency</div>
                <div className="font-mono text-sm font-semibold text-[var(--text-primary)] tnum mt-0.5">
                  {liveFrame ? `${liveFrame.inference_latency_ms} ms` : latestSession ? `${latestSession.avg_latency_ms} ms` : "—"}
                </div>
              </div>
              <div className="p-3">
                <div className="text-[var(--text-muted)]">Near-misses logged</div>
                <div className="font-mono text-sm font-semibold text-[var(--risk-med)] tnum mt-0.5">
                  {latestSession ? latestSession.near_miss_count : 0}
                </div>
              </div>
              <div className="p-3">
                <div className="text-[var(--text-muted)]">Active actors</div>
                <div className="font-mono text-sm font-semibold text-[var(--text-primary)] tnum mt-0.5">
                  {liveFrame ? liveFrame.active_tracks.length : activeSnapshot?.active_tracks.length ?? 0}
                </div>
              </div>
              <div className="p-3">
                <div className="text-[var(--text-muted)]">Peak session risk</div>
                <div className="font-mono text-sm font-semibold text-[var(--risk-high)] tnum mt-0.5">
                  {latestSession ? `${latestSession.peak_risk_score}/100` : `${currentRiskScore}/100`}
                </div>
              </div>
            </div>
            {latestSession && latestSession.incident_ids.length > 0 && (
              <div className="px-4 py-2.5 border-t border-[var(--border-subtle)] bg-[var(--bg-inset)] flex items-center justify-between text-xs gap-2">
                <span className="text-[var(--risk-med)] font-mono truncate tnum">
                  Saved: {latestSession.incident_ids.join(", ")}
                </span>
                <Link to="/near-miss-analytics" className="text-[var(--accent-sky)] hover:underline shrink-0">
                  Inspect →
                </Link>
              </div>
            )}
          </div>

          {latestSession && latestSession.timeline.length > 0 && (
            <div className="surface-panel rounded-lg p-4">
              <div className="text-xs font-medium text-[var(--text-secondary)] mb-2">Predictive risk timeline</div>
              <div className="h-40">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={latestSession.timeline}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                    <XAxis dataKey="timestamp_sec" stroke="#6B7280" fontSize={10} tickFormatter={(v) => `${v}s`} />
                    <YAxis domain={[0, 100]} stroke="#6B7280" fontSize={10} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "#11151C",
                        borderColor: "#2D3648",
                        fontSize: "12px",
                      }}
                    />
                    <Area type="monotone" dataKey="risk_score" stroke="#38BDF8" fill="rgba(56,189,248,0.14)" />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}
        </div>
      </div>

      {currentPairs.length > 0 && (
        <section className="space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-[var(--text-primary)]">
              Explainable risk diagnostics (current frame)
            </h2>
            <Link to="/collision-intelligence" className="text-xs text-[var(--accent-sky)] hover:underline">
              Full trajectory workbench →
            </Link>
          </div>
          <div className="grid md:grid-cols-2 gap-4">
            {currentPairs.slice(0, 4).map((p) => (
              <ExplainableAlertCard key={p.pair_key} pair={p} />
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
