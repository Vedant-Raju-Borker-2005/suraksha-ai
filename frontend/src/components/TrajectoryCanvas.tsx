import type { TrackState } from "../types";

interface TrajectoryCanvasProps {
  tracks?: TrackState[];
  customSeries?: Array<{
    name: string;
    color: string;
    points: number[][];
    dashed?: boolean;
  }>;
  width?: number;
  height?: number;
  title?: string;
}

export function TrajectoryCanvas({
  tracks = [],
  customSeries = [],
  width = 640,
  height = 420,
  title = "Trajectory & uncertainty plot",
}: TrajectoryCanvasProps) {
  return (
    <div className="surface-panel rounded-lg p-4 space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="text-sm font-semibold text-[var(--text-primary)]">{title}</span>
        <div className="flex items-center gap-3 text-[11px] font-mono text-[var(--text-muted)] tnum">
          <span className="flex items-center gap-1.5">
            <span className="w-2.5 h-0.5 bg-[#38BDF8]" /> VRU / History
          </span>
          <span className="flex items-center gap-1.5">
            <span className="w-2.5 h-0.5 bg-[#F59E0B]" /> 2.5s Prediction
          </span>
        </div>
      </div>

      <div className="relative w-full overflow-hidden rounded-md bg-[var(--bg-inset)] border border-[var(--border-subtle)]">
        <svg viewBox={`0 0 ${width} ${height}`} className="w-full h-auto block">
          {Array.from({ length: 8 }).map((_, i) => (
            <line
              key={`h-${i}`}
              x1={0}
              y1={(height / 8) * i}
              x2={width}
              y2={(height / 8) * i}
              stroke="rgba(255,255,255,0.04)"
            />
          ))}
          {Array.from({ length: 10 }).map((_, i) => (
            <line
              key={`v-${i}`}
              x1={(width / 10) * i}
              y1={0}
              x2={(width / 10) * i}
              y2={height}
              stroke="rgba(255,255,255,0.04)"
            />
          ))}

          {tracks.map((tr) => {
            const histStr = tr.trajectory_history.map((p) => `${p[0]},${p[1]}`).join(" ");
            const predPts = [tr.center, ...tr.predicted_path];
            const predStr = predPts.map((p) => `${p[0]},${p[1]}`).join(" ");
            const color = tr.is_vru ? "#38BDF8" : "#2563EB";
            const lastPred = tr.predicted_path[tr.predicted_path.length - 1];
            const lastRadius = tr.uncertainty_radii[tr.uncertainty_radii.length - 1] ?? 18;
            return (
              <g key={tr.track_id}>
                {tr.trajectory_history.length >= 2 && (
                  <polyline fill="none" stroke={color} strokeWidth="2.5" strokeOpacity="0.85" points={histStr} />
                )}
                {tr.predicted_path.length >= 1 && (
                  <>
                    <polyline
                      fill="none"
                      stroke="#F59E0B"
                      strokeWidth="2"
                      strokeDasharray="5,4"
                      points={predStr}
                    />
                    {lastPred && (
                      <circle
                        cx={lastPred[0]}
                        cy={lastPred[1]}
                        r={Math.min(48, lastRadius * 0.5)}
                        fill="rgba(245,158,11,0.10)"
                        stroke="rgba(245,158,11,0.40)"
                        strokeWidth="1"
                      />
                    )}
                  </>
                )}
                <circle cx={tr.center[0]} cy={tr.center[1]} r="5.5" fill={color} stroke="#090B0E" strokeWidth="2" />
                <text
                  x={tr.center[0] + 9}
                  y={tr.center[1] - 6}
                  fill="#F3F4F6"
                  fontSize="11"
                  fontFamily="JetBrains Mono, monospace"
                >
                  #{tr.track_id} {tr.label}
                </text>
              </g>
            );
          })}

          {customSeries.map((s) => {
            const pts = s.points.map((p) => `${p[0]},${p[1]}`).join(" ");
            const start = s.points[0];
            const end = s.points[s.points.length - 1];
            return (
              <g key={s.name}>
                <polyline
                  fill="none"
                  stroke={s.color}
                  strokeWidth={s.dashed ? 2 : 3}
                  strokeDasharray={s.dashed ? "6,5" : undefined}
                  points={pts}
                />
                {start && <circle cx={start[0]} cy={start[1]} r="5.5" fill={s.color} />}
                {end && <circle cx={end[0]} cy={end[1]} r="4" fill={s.color} fillOpacity="0.6" />}
                {start && (
                  <text
                    x={start[0] + 8}
                    y={start[1] - 8}
                    fill={s.color}
                    fontSize="11"
                    fontFamily="JetBrains Mono, monospace"
                  >
                    {s.name}
                  </text>
                )}
              </g>
            );
          })}
        </svg>
      </div>
    </div>
  );
}
