import type { RiskLevel } from "../types";

interface RiskTrafficLightProps {
  level: RiskLevel;
  score: number;
  banner: string;
}

const BADGE_STYLE: Record<RiskLevel, string> = {
  CRITICAL: "bg-[#EF4444]/15 text-[#FCA5A5] border-[#EF4444]/35",
  HIGH: "bg-[#F97316]/15 text-[#FDBA74] border-[#F97316]/35",
  MEDIUM: "bg-[#F59E0B]/15 text-[#FDE68A] border-[#F59E0B]/35",
  LOW: "bg-[#10B981]/15 text-[#6EE7B7] border-[#10B981]/35",
};

const BAR_COLOR: Record<RiskLevel, string> = {
  CRITICAL: "bg-[var(--risk-crit)]",
  HIGH: "bg-[var(--risk-high)]",
  MEDIUM: "bg-[var(--risk-med)]",
  LOW: "bg-[var(--risk-low)]",
};

export function RiskTrafficLight({ level, score, banner }: RiskTrafficLightProps) {
  const isLow = level === "LOW";
  const isMed = level === "MEDIUM";
  const isHigh = level === "HIGH" || level === "CRITICAL";

  return (
    <div className="surface-panel rounded-lg p-4 space-y-3">
      <div className="flex items-center gap-3.5">
        <div className="flex flex-col gap-1.5 bg-[var(--bg-inset)] border border-[var(--border-subtle)] rounded-md p-1.5">
          <span
            className={`w-3 h-3 rounded-full ${isHigh ? "bg-[var(--risk-crit)]" : "bg-white/[0.07]"}`}
            title="High / Critical"
          />
          <span
            className={`w-3 h-3 rounded-full ${isMed ? "bg-[var(--risk-med)]" : "bg-white/[0.07]"}`}
            title="Medium Caution"
          />
          <span
            className={`w-3 h-3 rounded-full ${isLow ? "bg-[var(--risk-low)]" : "bg-white/[0.07]"}`}
            title="Safe Movement"
          />
        </div>

        <div className="flex-1 min-w-0">
          <div className="flex items-center justify-between gap-2">
            <span className={`text-[11px] font-semibold px-2 py-0.5 rounded border ${BADGE_STYLE[level]}`}>
              {level}
            </span>
            <span className="font-mono text-lg font-semibold text-[var(--text-primary)] tnum">
              {score.toFixed(1)}
              <span className="text-xs text-[var(--text-muted)]">/100</span>
            </span>
          </div>
          <p className="mt-1 text-xs font-medium text-[var(--text-secondary)] truncate">{banner}</p>
        </div>
      </div>

      <div className="w-full h-1.5 rounded-full bg-[var(--bg-inset)] overflow-hidden">
        <div
          className={`h-full ${BAR_COLOR[level]} transition-[width] duration-150`}
          style={{ width: `${Math.min(100, Math.max(2, score))}%` }}
        />
      </div>
    </div>
  );
}
