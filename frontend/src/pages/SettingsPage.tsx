import { useEffect, useState } from "react";
import { Cpu, Lock, Radio, Save, Trash2 } from "lucide-react";
import { api } from "../services/api";
import { useApp } from "../context/AppContext";
import type { SystemSettings } from "../types";

export function SettingsPage() {
  const { cameras, settings, refreshAll } = useApp();
  const [form, setForm] = useState<SystemSettings | null>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [evalReport, setEvalReport] = useState<{ available: boolean; report?: Record<string, unknown> } | null>(null);

  useEffect(() => {
    if (settings) setForm(settings);
    api.getEvaluationReport().then(setEvalReport).catch(() => {});
  }, [settings]);

  const handleSave = async () => {
    if (!form) return;
    await api.updateSettings(form);
    await refreshAll();
    setStatusMsg("Runtime model, alert, and privacy settings saved.");
  };

  const handleTestHardware = async () => {
    const res = await api.testHardware("HIGH");
    setStatusMsg(
      res.dispatched
        ? "ESP32 hardware signal dispatched successfully."
        : `Hardware bridge (${res.mode ?? "standby"}): ${res.detail ?? "Ready"}`
    );
  };

  const handlePurge = async () => {
    const res = await api.purgeUploads();
    setStatusMsg(`Purged ${res.purged_files} temporary raw upload files.`);
  };

  const handleResetDemo = async () => {
    const res = await api.resetDemoRecords();
    await refreshAll();
    setStatusMsg(`Cleared ${res.deleted_demo_incidents} demo incidents and ${res.deleted_demo_sessions} demo sessions.`);
  };

  const handleToggleCalib = async (camId: string, currentlyCalibrated: boolean) => {
    await api.updateCamera(camId, {
      is_calibrated: !currentlyCalibrated,
      pixels_per_meter: !currentlyCalibrated ? 22.0 : undefined,
    });
    await refreshAll();
    setStatusMsg(`Updated calibration flag for ${camId}.`);
  };

  return (
    <div className="space-y-5">
      <div className="pb-3 border-b border-[var(--border-subtle)]">
        <h1 className="text-xl font-semibold text-[var(--text-primary)]">System configuration &amp; benchmarks</h1>
        <p className="text-xs text-[var(--text-secondary)] mt-0.5">
          Manage camera calibration, YOLOv8n detection thresholds, privacy redaction, optional ESP32 hardware alerts,
          and measured benchmark reports.
        </p>
      </div>

      {statusMsg && (
        <div className="rounded-md border border-[#38BDF8]/35 bg-[var(--accent-sky-soft)] px-4 py-2.5 text-xs text-[var(--accent-sky)]">
          {statusMsg}
        </div>
      )}

      {form && (
        <div className="grid lg:grid-cols-2 gap-5 items-start">
          <div className="surface-panel rounded-lg p-5 space-y-4">
            <div className="text-sm font-semibold text-[var(--text-primary)] flex items-center gap-2">
              <Cpu className="w-4 h-4 text-[var(--accent-sky)]" />
              Detection &amp; alert thresholds
            </div>

            <div>
              <div className="flex justify-between text-xs mb-1">
                <span className="text-[var(--text-secondary)]">Detection confidence threshold</span>
                <span className="font-mono text-[var(--accent-sky)] tnum">{form.confidence_threshold.toFixed(2)}</span>
              </div>
              <input
                aria-label="Detection confidence threshold"
                type="range"
                min={0.15}
                max={0.8}
                step={0.05}
                value={form.confidence_threshold}
                onChange={(e) => setForm({ ...form, confidence_threshold: Number(e.target.value) })}
                className="w-full accent-[#2563EB]"
              />
            </div>

            <div>
              <div className="flex justify-between text-xs mb-1">
                <span className="text-[var(--text-secondary)]">Near-miss trigger risk threshold</span>
                <span className="font-mono text-[var(--accent-sky)] tnum">{form.near_miss_risk_threshold}</span>
              </div>
              <input
                aria-label="Near-miss trigger risk threshold"
                type="range"
                min={40}
                max={90}
                step={5}
                value={form.near_miss_risk_threshold}
                onChange={(e) => setForm({ ...form, near_miss_risk_threshold: Number(e.target.value) })}
                className="w-full accent-[#2563EB]"
              />
            </div>

            <label className="flex items-center justify-between text-xs text-[var(--text-primary)] pt-1">
              <span>Enable synthesized audio alerts</span>
              <input
                type="checkbox"
                checked={form.audio_alerts_enabled}
                onChange={(e) => setForm({ ...form, audio_alerts_enabled: e.target.checked })}
                className="accent-[#2563EB]"
              />
            </label>

            <div className="pt-3 border-t border-[var(--border-subtle)] space-y-3">
              <div className="flex items-center gap-3">
                <img
                  src="/images/edge-hardware.jpg"
                  alt="Roadside Edge AI Vision Sensor"
                  className="w-24 h-14 rounded-md object-cover border border-[var(--border-subtle)] shrink-0"
                />
                <div>
                  <div className="text-xs font-semibold text-[var(--text-primary)] flex items-center gap-1.5">
                    <Radio className="w-3.5 h-3.5 text-[var(--risk-med)]" />
                    Optional ESP32 hardware bridge (LED &amp; buzzer)
                  </div>
                  <p className="text-[11px] text-[var(--text-muted)] mt-0.5">
                    Connect roadside warning beacons or test standby signal dispatch.
                  </p>
                </div>
              </div>
              <label className="flex items-center justify-between text-xs text-[var(--text-primary)]">
                <span>Enable ESP32 HTTP webhook</span>
                <input
                  type="checkbox"
                  checked={form.esp32_enabled}
                  onChange={(e) => setForm({ ...form, esp32_enabled: e.target.checked })}
                  className="accent-[#2563EB]"
                />
              </label>
              <input
                type="text"
                placeholder="http://192.168.1.55/alert (optional)"
                value={form.esp32_webhook_url}
                onChange={(e) => setForm({ ...form, esp32_webhook_url: e.target.value })}
                className="w-full bg-[var(--bg-inset)] border border-[var(--border-subtle)] rounded-md px-3 py-2 text-xs text-[var(--text-primary)]"
              />
              <button
                type="button"
                onClick={() => void handleTestHardware()}
                className="btn-press px-3 py-1.5 rounded-md bg-[var(--bg-elevated)] border border-[var(--border-subtle)] text-xs text-[var(--text-primary)] hover:border-[var(--border-hover)]"
              >
                Test hardware bridge signal
              </button>
            </div>
          </div>

          <div className="surface-panel rounded-lg p-5 space-y-4">
            <div className="text-sm font-semibold text-[var(--text-primary)] flex items-center gap-2">
              <Lock className="w-4 h-4 text-[var(--accent-sky)]" />
              Privacy-first controls &amp; camera registry
            </div>

            <label className="flex items-center justify-between text-xs text-[var(--text-primary)]">
              <span>Blur faces &amp; license plate zones by default</span>
              <input
                type="checkbox"
                checked={form.privacy_blur_default}
                onChange={(e) => setForm({ ...form, privacy_blur_default: e.target.checked })}
                className="accent-[#2563EB]"
              />
            </label>

            <label className="flex items-center justify-between text-xs text-[var(--text-primary)]">
              <span>Retain raw uploaded video files (disabled = auto-delete)</span>
              <input
                type="checkbox"
                checked={form.retain_raw_uploads}
                onChange={(e) => setForm({ ...form, retain_raw_uploads: e.target.checked })}
                className="accent-[#2563EB]"
              />
            </label>

            <div className="flex flex-wrap gap-2 pt-1">
              <button
                type="button"
                onClick={() => void handleSave()}
                className="btn-press inline-flex items-center gap-1.5 px-3.5 py-2 rounded-md bg-[var(--accent-primary)] hover:bg-[var(--accent-primary-hover)] text-white font-medium text-xs"
              >
                <Save className="w-3.5 h-3.5" />
                Save configuration
              </button>
              <button
                type="button"
                onClick={() => void handlePurge()}
                className="btn-press inline-flex items-center gap-1.5 px-3 py-2 rounded-md bg-[var(--bg-elevated)] border border-[var(--border-subtle)] text-xs text-[var(--text-primary)]"
              >
                <Trash2 className="w-3.5 h-3.5" />
                Purge raw uploads
              </button>
              <button
                type="button"
                onClick={() => void handleResetDemo()}
                className="btn-press inline-flex items-center gap-1.5 px-3 py-2 rounded-md bg-[#EF4444]/10 border border-[#EF4444]/35 text-xs text-[#FCA5A5]"
              >
                Reset demo records
              </button>
            </div>

            <div className="pt-3 border-t border-[var(--border-subtle)]">
              <div className="text-xs font-medium text-[var(--text-secondary)] mb-2 tnum">
                Camera nodes &amp; calibration ({cameras.length})
              </div>
              <div className="divide-y divide-[var(--border-subtle)] max-h-48 overflow-y-auto text-xs">
                {cameras.map((c) => (
                  <div key={c.id} className="flex items-center justify-between py-2 gap-2">
                    <div className="truncate">
                      <span className="font-mono text-[var(--accent-sky)]">{c.id}</span> — {c.name}
                    </div>
                    <button
                      type="button"
                      onClick={() => void handleToggleCalib(c.id, c.is_calibrated)}
                      className="font-mono text-[11px] px-2 py-0.5 rounded bg-[var(--bg-inset)] border border-[var(--border-subtle)] text-[var(--text-secondary)] hover:text-[var(--text-primary)] shrink-0 tnum"
                    >
                      {c.is_calibrated ? `${c.pixels_per_meter} px/m` : "Uncalibrated"}
                    </button>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}

      {evalReport?.available && evalReport.report && (
        <div className="surface-panel rounded-lg p-5 space-y-2">
          <div className="text-sm font-semibold text-[var(--risk-low)]">
            Measured model &amp; pipeline benchmark (docs/evaluation_report.json)
          </div>
          <pre className="text-[11px] font-mono text-[var(--text-secondary)] bg-[var(--bg-inset)] border border-[var(--border-subtle)] p-3 rounded-md overflow-x-auto max-h-64">
            {JSON.stringify(evalReport.report, null, 2)}
          </pre>
        </div>
      )}
    </div>
  );
}
