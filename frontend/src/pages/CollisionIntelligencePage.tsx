import { useState } from "react";
import { Link } from "react-router-dom";
import { Crosshair } from "lucide-react";
import { useApp } from "../context/AppContext";
import { TrajectoryCanvas } from "../components/TrajectoryCanvas";
import { ExplainableAlertCard } from "../components/ExplainableAlertCard";

export function CollisionIntelligencePage() {
  const { latestSession } = useApp();
  const [frameIdx, setFrameIdx] = useState(0);

  if (!latestSession || latestSession.key_frames.length === 0) {
    return (
      <div className="surface-panel rounded-lg p-8 text-center space-y-3">
        <Crosshair className="w-8 h-8 text-[var(--accent-sky)] mx-auto" />
        <h1 className="text-lg font-semibold text-[var(--text-primary)]">Trajectory &amp; collision kinematics</h1>
        <p className="text-xs text-[var(--text-secondary)] max-w-md mx-auto">
          No active session is loaded. Process a sample clip or upload traffic footage in Command Centre to inspect
          persistent tracks, 2.5s trajectory rollouts, and explainable risk scores.
        </p>
        <Link
          to="/command-centre"
          className="btn-press inline-block px-4 py-2 rounded-md bg-[var(--accent-primary)] text-white text-xs font-medium"
        >
          Open Command Centre
        </Link>
      </div>
    );
  }

  const safeIdx = Math.min(frameIdx, latestSession.key_frames.length - 1);
  const frame = latestSession.key_frames[safeIdx];

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-4 pb-3 border-b border-[var(--border-subtle)]">
        <div>
          <h1 className="text-xl font-semibold text-[var(--text-primary)]">Trajectory &amp; collision kinematics</h1>
          <p className="text-xs text-[var(--text-secondary)] mt-0.5 font-mono">
            Session {latestSession.session_id} • {latestSession.source_name}
          </p>
        </div>
        <div className="flex items-center gap-3">
          <span className="text-xs text-[var(--text-secondary)]">Frame</span>
          <input
            aria-label="Inspect frame"
            type="range"
            min={0}
            max={latestSession.key_frames.length - 1}
            value={safeIdx}
            onChange={(e) => setFrameIdx(Number(e.target.value))}
            className="w-48 accent-[#2563EB]"
          />
          <span className="text-xs font-mono text-[var(--accent-sky)] tnum">
            #{frame.frame_index} ({frame.timestamp_sec}s)
          </span>
        </div>
      </div>

      <div className="grid lg:grid-cols-2 gap-5 items-start">
        <TrajectoryCanvas tracks={frame.active_tracks} />

        <div className="surface-panel rounded-lg overflow-hidden">
          <div className="px-4 py-3 border-b border-[var(--border-subtle)] text-sm font-semibold text-[var(--text-primary)]">
            Tracked road users ({frame.active_tracks.length})
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-[var(--bg-inset)] text-[var(--text-muted)] border-b border-[var(--border-subtle)]">
                <tr>
                  <th className="py-2.5 px-4 font-medium">ID</th>
                  <th className="py-2.5 px-4 font-medium">Class</th>
                  <th className="py-2.5 px-4 font-medium">Conf</th>
                  <th className="py-2.5 px-4 font-medium">Velocity</th>
                  <th className="py-2.5 px-4 font-medium">Protection</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border-subtle)] tnum">
                {frame.active_tracks.map((tr) => (
                  <tr key={tr.track_id}>
                    <td className="py-2.5 px-4 font-mono text-[var(--accent-sky)]">#{tr.track_id}</td>
                    <td className="py-2.5 px-4 capitalize text-[var(--text-primary)]">{tr.label}</td>
                    <td className="py-2.5 px-4 font-mono">{(tr.confidence * 100).toFixed(0)}%</td>
                    <td className="py-2.5 px-4 font-mono">
                      {tr.speed_kmh_est !== null ? `~${tr.speed_kmh_est} km/h` : `${tr.speed_px_s} px/s`}
                    </td>
                    <td className="py-2.5 px-4">
                      {tr.is_vru ? (
                        <span className="px-2 py-0.5 rounded bg-[var(--accent-sky-soft)] text-[var(--accent-sky)] border border-[#38BDF8]/25 text-[11px] font-medium">
                          VRU priority
                        </span>
                      ) : (
                        <span className="text-[var(--text-muted)] text-[11px]">Standard</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      <div className="space-y-3">
        <h2 className="text-sm font-semibold text-[var(--text-primary)]">Pairwise risk evaluation</h2>
        {frame.pair_risks.length === 0 ? (
          <div className="surface-panel rounded-lg p-6 text-xs text-[var(--text-secondary)]">
            Fewer than two moving road users detected in this frame.
          </div>
        ) : (
          <div className="grid md:grid-cols-2 gap-4">
            {frame.pair_risks.map((pair) => (
              <ExplainableAlertCard key={pair.pair_key} pair={pair} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
