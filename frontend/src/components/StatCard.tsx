import type { ReactNode } from "react";
import { NumberTicker } from "./ui/number-ticker";

interface StatCardProps {
  label: string;
  value: string | number;
  subtext?: string;
  accent?: "cyan" | "amber" | "red" | "emerald" | "blue";
  icon?: ReactNode;
}

const DOT_COLOR = {
  cyan: "bg-[var(--accent-sky)]",
  blue: "bg-[var(--accent-primary)]",
  amber: "bg-[var(--risk-med)]",
  red: "bg-[var(--risk-crit)]",
  emerald: "bg-[var(--risk-low)]",
};

export function StatCard({ label, value, subtext, accent = "blue", icon }: StatCardProps) {
  return (
    <div className="surface-panel surface-panel-hover rounded-lg p-4">
      <div className="flex items-center justify-between gap-2 text-xs font-medium text-[var(--text-secondary)]">
        <span className="flex items-center gap-2">
          <span className={`w-1.5 h-1.5 rounded-full ${DOT_COLOR[accent]}`} />
          {label}
        </span>
        {icon && <span className="text-[var(--text-muted)]">{icon}</span>}
      </div>
      <div className="mt-2 text-2xl font-semibold tracking-tight text-[var(--text-primary)] font-mono tnum">
        {typeof value === "number" ? <NumberTicker value={value} /> : value}
      </div>
      {subtext && <div className="mt-1 text-xs text-[var(--text-muted)] tnum">{subtext}</div>}
    </div>
  );
}
