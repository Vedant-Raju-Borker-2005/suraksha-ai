import { useEffect, useState } from "react";
import { AlertCircle, RotateCcw, TrendingDown } from "lucide-react";
import { api } from "../services/api";
import type { ActorSimState, WhatIfSimulationResponse } from "../types";
import { TrajectoryCanvas } from "../components/TrajectoryCanvas";

interface Preset {
  id: string;
  name: string;
  description: string;
  actor_a: ActorSimState;
  actor_b: ActorSimState;
  pixels_per_meter: number;
  from_incident?: boolean;
}

export function WhatIfSimulatorPage() {
  const [presets, setPresets] = useState<Preset[]>([]);
  const [selectedPresetId, setSelectedPresetId] = useState("");
  const [speedScale, setSpeedScale] = useState(0.65);
  const [headingDelta, setHeadingDelta] = useState(0);
  const [pedOffset, setPedOffset] = useState(0.0);
  const [earlyWarning, setEarlyWarning] = useState(0.8);
  const [result, setResult] = useState<WhatIfSimulationResponse | null>(null);
  const [running, setRunning] = useState(false);

  useEffect(() => {
    api.getSimulatorPresets().then((data) => {
      setPresets(data.presets);
      if (data.presets.length > 0) {
        setSelectedPresetId(data.presets[0].id);
      }
    });
  }, []);

  const currentPreset = presets.find((p) => p.id === selectedPresetId);

  const runSim = async (preset: Preset | undefined = currentPreset) => {
    if (!preset) return;
    setRunning(true);
    try {
      const res = await api.runSimulation({
        scenario_name: preset.name,
        actor_a: preset.actor_a,
        actor_b: preset.actor_b,
        pixels_per_meter: preset.pixels_per_meter || 22.0,
        actor_a_speed_scale: speedScale,
        actor_a_heading_delta_deg: headingDelta,
        actor_b_timing_offset_sec: pedOffset,
        early_warning_lead_sec: earlyWarning,
        braking_deceleration_scale: 0.4,
      });
      setResult(res);
    } finally {
      setRunning(false);
    }
  };

  useEffect(() => {
    if (currentPreset) {
      void runSim(currentPreset);
    }
  }, [selectedPresetId, speedScale, headingDelta, pedOffset, earlyWarning]);

  const resetControls = () => {
    setSpeedScale(1.0);
    setHeadingDelta(0);
    setPedOffset(0.0);
    setEarlyWarning(0.0);
  };

  const series = result
    ? [
        { name: "Orig A", color: "#F97316", points: result.original_trajectories.actor_a, dashed: true },
        { name: "Orig B", color: "#F59E0B", points: result.original_trajectories.actor_b, dashed: true },
        { name: "Sim A", color: "#38BDF8", points: result.simulated_trajectories.actor_a, dashed: false },
        { name: "Sim B", color: "#10B981", points: result.simulated_trajectories.actor_b, dashed: false },
      ]
    : [];

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-4 pb-3 border-b border-[var(--border-subtle)]">
        <div>
          <h1 className="text-xl font-semibold text-[var(--text-primary)]">Counterfactual What-If Studio</h1>
          <p className="text-xs text-[var(--text-secondary)] mt-0.5">
            Test speed calming, early warning lead times, evasive steering, and pedestrian crossing timing on real or
            canonical interactions.
          </p>
        </div>

        <select
          aria-label="Select simulation scenario"
          value={selectedPresetId}
          onChange={(e) => setSelectedPresetId(e.target.value)}
          className="bg-[var(--bg-surface)] border border-[var(--border-subtle)] rounded-md px-3 py-1.5 text-xs text-[var(--text-primary)] max-w-md"
        >
          {presets.map((p) => (
            <option key={p.id} value={p.id}>
              {p.from_incident ? "[Recorded] " : ""}
              {p.name}
            </option>
          ))}
        </select>
      </div>

      <div className="rounded-md border border-[#F59E0B]/30 bg-[#F59E0B]/[0.06] px-4 py-2.5 flex items-start gap-2.5 text-xs text-[#FDE68A]">
        <AlertCircle className="w-4 h-4 text-[var(--risk-med)] shrink-0 mt-0.5" />
        <span>
          <strong>Simulation notice:</strong>{" "}
          {result?.disclaimer ??
            "Model-based counterfactual kinematic simulation using current motion estimates; not guaranteed real-world outcomes."}
        </span>
      </div>

      <div className="grid lg:grid-cols-[minmax(0,1fr)_minmax(0,2fr)] gap-5 items-start">
        <div className="surface-panel rounded-lg p-5 space-y-5">
          <div className="flex items-center justify-between">
            <span className="text-sm font-semibold text-[var(--text-primary)]">Intervention parameters</span>
            <button
              type="button"
              onClick={resetControls}
              className="text-xs text-[var(--text-muted)] hover:text-[var(--text-primary)] inline-flex items-center gap-1"
            >
              <RotateCcw className="w-3 h-3" />
              Baseline
            </button>
          </div>

          <div>
            <div className="flex justify-between text-xs mb-1.5">
              <span className="text-[var(--text-secondary)]">Vehicle speed scale</span>
              <span className="font-mono text-[var(--accent-sky)] tnum">{Math.round(speedScale * 100)}%</span>
            </div>
            <input
              aria-label="Approaching vehicle speed scale"
              type="range"
              min={0.2}
              max={1.3}
              step={0.05}
              value={speedScale}
              onChange={(e) => setSpeedScale(Number(e.target.value))}
              className="w-full accent-[#2563EB]"
            />
          </div>

          <div>
            <div className="flex justify-between text-xs mb-1.5">
              <span className="text-[var(--text-secondary)]">Early warning lead time</span>
              <span className="font-mono text-[var(--accent-sky)] tnum">{earlyWarning.toFixed(1)} s</span>
            </div>
            <input
              aria-label="Early warning lead time"
              type="range"
              min={0}
              max={2.0}
              step={0.1}
              value={earlyWarning}
              onChange={(e) => setEarlyWarning(Number(e.target.value))}
              className="w-full accent-[#2563EB]"
            />
          </div>

          <div>
            <div className="flex justify-between text-xs mb-1.5">
              <span className="text-[var(--text-secondary)]">Evasive steering angle (Δθ)</span>
              <span className="font-mono text-[var(--accent-sky)] tnum">{headingDelta}°</span>
            </div>
            <input
              aria-label="Vehicle evasive steering"
              type="range"
              min={-45}
              max={45}
              step={5}
              value={headingDelta}
              onChange={(e) => setHeadingDelta(Number(e.target.value))}
              className="w-full accent-[#2563EB]"
            />
          </div>

          <div>
            <div className="flex justify-between text-xs mb-1.5">
              <span className="text-[var(--text-secondary)]">Pedestrian crossing timing offset</span>
              <span className="font-mono text-[var(--accent-sky)] tnum">
                {pedOffset >= 0 ? `+${pedOffset.toFixed(1)}` : pedOffset.toFixed(1)} s
              </span>
            </div>
            <input
              aria-label="Pedestrian crossing timing offset"
              type="range"
              min={-2.0}
              max={2.0}
              step={0.2}
              value={pedOffset}
              onChange={(e) => setPedOffset(Number(e.target.value))}
              className="w-full accent-[#2563EB]"
            />
          </div>

          <button
            type="button"
            disabled={running}
            onClick={() => void runSim()}
            className="btn-press w-full py-2 rounded-md bg-[var(--accent-primary)] hover:bg-[var(--accent-primary-hover)] text-white font-medium text-xs"
          >
            {running ? "Simulating..." : "Re-run simulation"}
          </button>
        </div>

        <div className="space-y-4">
          {result && (
            <div className="surface-panel rounded-lg grid sm:grid-cols-3 divide-y sm:divide-y-0 sm:divide-x divide-[var(--border-subtle)]">
              <div className="p-4">
                <div className="text-xs text-[var(--text-secondary)]">Original baseline risk</div>
                <div className="mt-1 text-2xl font-semibold font-mono text-[var(--risk-crit)] tnum">
                  {result.original_risk_score.toFixed(1)}/100
                </div>
                <div className="text-xs text-[var(--text-muted)] font-mono mt-1 tnum">
                  {result.original_risk_level} • TTC:{" "}
                  {result.original_ttc_sec !== null ? `${result.original_ttc_sec}s` : "N/A"}
                </div>
              </div>

              <div className="p-4">
                <div className="text-xs text-[var(--text-secondary)]">Simulated intervention risk</div>
                <div className="mt-1 text-2xl font-semibold font-mono text-[var(--accent-sky)] tnum">
                  {result.simulated_risk_score.toFixed(1)}/100
                </div>
                <div className="text-xs text-[var(--text-muted)] font-mono mt-1 tnum">
                  {result.simulated_risk_level} • TTC:{" "}
                  {result.simulated_ttc_sec !== null ? `${result.simulated_ttc_sec}s` : "Safe"}
                </div>
              </div>

              <div className="p-4">
                <div className="text-xs text-[var(--text-secondary)] flex items-center gap-1">
                  <TrendingDown className="w-3.5 h-3.5 text-[var(--risk-low)]" />
                  Estimated risk reduction
                </div>
                <div className="mt-1 text-2xl font-semibold font-mono text-[var(--risk-low)] tnum">
                  {result.risk_reduction_pct.toFixed(1)}%
                </div>
                <div className="text-xs text-[var(--text-muted)] font-mono mt-1 tnum">
                  CPA gap: {result.original_cpa_px.toFixed(0)}px → {result.simulated_cpa_px.toFixed(0)}px
                </div>
              </div>
            </div>
          )}

          <TrajectoryCanvas
            customSeries={series}
            title="Baseline (dashed) vs. simulated counterfactual trajectories (solid)"
          />
        </div>
      </div>
    </div>
  );
}
