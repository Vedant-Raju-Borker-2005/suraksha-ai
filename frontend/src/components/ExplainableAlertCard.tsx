import { AlertTriangle, ShieldCheck } from "lucide-react";
import type { CollisionPairRisk } from "../types";

export function ExplainableAlertCard({ pair }: { pair: CollisionPairRisk }) {
  const high = pair.risk_level === "HIGH" || pair.risk_level === "CRITICAL";
  const accentBorder =
    pair.risk_level === "CRITICAL"
      ? "border-l-[var(--risk-crit)]"
      : pair.risk_level === "HIGH"
      ? "border-l-[var(--risk-high)]"
      : pair.risk_level === "MEDIUM"
      ? "border-l-[var(--risk-med)]"
      : "border-l-[var(--risk-low)]";

  return (
    <div className={`surface-panel rounded-lg p-4 border-l-2 ${accentBorder} space-y-3`}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2 min-w-0">
          {high ? (
            <AlertTriangle className="w-4 h-4 text-[var(--risk-high)] shrink-0" />
          ) : (
            <ShieldCheck className="w-4 h-4 text-[var(--risk-low)] shrink-0" />
          )}
          <span className="text-sm font-semibold text-[var(--text-primary)] truncate">
            {pair.risk_level} — {pair.label_a} (#{pair.track_a_id}) &amp; {pair.label_b} (#{pair.track_b_id})
          </span>
          {pair.vru_involved && (
            <span className="text-[11px] font-medium px-2 py-0.5 rounded bg-[var(--accent-sky-soft)] text-[var(--accent-sky)] border border-[#38BDF8]/25">
              VRU priority
            </span>
          )}
        </div>
        <div className="font-mono text-sm font-semibold text-[var(--text-primary)] tnum">
          {pair.risk_score.toFixed(1)}/100
        </div>
      </div>

      <div className="flex flex-wrap gap-x-5 gap-y-1 text-xs text-[var(--text-secondary)] font-mono tnum">
        <span>
          TTC:{" "}
          {pair.ttc_sec !== null
            ? `${pair.ttc_sec.toFixed(2)}s (${pair.ttc_is_calibrated ? "calibrated" : "px proxy"})`
            : "No collision course"}
        </span>
        <span>
          CPA gap:{" "}
          {pair.cpa_distance_m !== null ? `${pair.cpa_distance_m.toFixed(2)}m` : `${pair.cpa_distance_px.toFixed(0)}px`}
        </span>
        <span>Closing: {pair.closing_speed_px_s.toFixed(1)} px/s</span>
      </div>

      <div className="pt-2.5 border-t border-[var(--border-subtle)]">
        <div className="text-xs font-medium text-[var(--text-secondary)] mb-1.5">Contributing risk factors</div>
        <ul className="space-y-1 text-xs text-[var(--text-primary)]">
          {pair.reasons.map((r, idx) => (
            <li key={idx} className="flex items-start gap-2">
              <span className="text-[var(--text-muted)] mt-0.5">•</span>
              <span>{r}</span>
            </li>
          ))}
        </ul>
      </div>

      <div className="pt-2.5 border-t border-[var(--border-subtle)] grid grid-cols-2 sm:grid-cols-5 gap-2 text-[11px]">
        {Object.entries(pair.factor_breakdown).map(([k, v]) => (
          <div key={k} className="px-2 py-1.5 rounded bg-[var(--bg-inset)]">
            <div className="text-[var(--text-muted)] truncate capitalize">{k.replace(/_/g, " ")}</div>
            <div className="font-mono font-semibold text-[var(--text-primary)] tnum mt-0.5">+{v}</div>
          </div>
        ))}
      </div>
    </div>
  );
}
