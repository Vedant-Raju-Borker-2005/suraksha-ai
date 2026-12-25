import { useEffect, useState } from "react";
import { CheckCircle2 } from "lucide-react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../services/api";
import type { NearMissIncident } from "../types";

export function NearMissAnalyticsPage() {
  const [incidents, setIncidents] = useState<NearMissIncident[]>([]);
  const [heatmap, setHeatmap] = useState<{
    cols: number;
    rows: number;
    cells: Array<{ row: number; col: number; count: number; intensity: number; risk_sum: number }>;
  } | null>(null);
  const [riskFilter, setRiskFilter] = useState("");
  const [vruOnly, setVruOnly] = useState(false);
  const [selected, setSelected] = useState<NearMissIncident | null>(null);

  const load = async () => {
    const [incs, hm] = await Promise.all([
      api.getIncidents({ risk_level: riskFilter || undefined, vru_only: vruOnly }),
      api.getHeatmap(),
    ]);
    setIncidents(incs);
    setHeatmap(hm);
    if (incs.length > 0 && !selected) setSelected(incs[0]);
  };

  useEffect(() => {
    void load();
  }, [riskFilter, vruOnly]);

  const handleAck = async (inc: NearMissIncident) => {
    const updated = await api.acknowledgeIncident(
      inc.incident_id,
      !inc.acknowledged,
      inc.notes || "Reviewed by operator"
    );
    setIncidents((prev) => prev.map((p) => (p.incident_id === updated.incident_id ? updated : p)));
    setSelected(updated);
  };

  const typeSummary = Object.entries(
    incidents.reduce<Record<string, number>>((acc, cur) => {
      acc[cur.interaction_type] = (acc[cur.interaction_type] ?? 0) + 1;
      return acc;
    }, {})
  ).map(([type, count]) => ({ type: type.replace(/_/g, " "), count }));

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-4 pb-3 border-b border-[var(--border-subtle)]">
        <div>
          <h1 className="text-xl font-semibold text-[var(--text-primary)]">Near-miss investigation ledger</h1>
          <p className="text-xs text-[var(--text-secondary)] mt-0.5">
            Close interactions logged automatically when high-risk trajectories clear without impact.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <div className="inline-flex rounded-md bg-[var(--bg-inset)] border border-[var(--border-subtle)] p-0.5 text-xs">
            {["", "CRITICAL", "HIGH", "MEDIUM"].map((lvl) => (
              <button
                key={lvl || "all"}
                type="button"
                onClick={() => setRiskFilter(lvl)}
                className={`px-2.5 py-1 rounded transition-colors ${
                  riskFilter === lvl
                    ? "bg-[var(--bg-elevated)] text-[var(--text-primary)] font-medium"
                    : "text-[var(--text-muted)] hover:text-[var(--text-secondary)]"
                }`}
              >
                {lvl || "All"}
              </button>
            ))}
          </div>

          <label className="flex items-center gap-2 text-xs text-[var(--text-secondary)] cursor-pointer">
            <input
              type="checkbox"
              checked={vruOnly}
              onChange={(e) => setVruOnly(e.target.checked)}
              className="accent-[#2563EB]"
            />
            VRU only
          </label>
        </div>
      </div>

      <div className="grid lg:grid-cols-2 gap-5">
        <div className="surface-panel rounded-lg p-4 space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-sm font-semibold text-[var(--text-primary)]">Camera-plane conflict heatmap</span>
            <span className="text-xs font-mono text-[var(--text-muted)] tnum">12×8 zones</span>
          </div>
          {heatmap && (
            <div
              className="grid gap-1 bg-[var(--bg-inset)] p-2 rounded-md border border-[var(--border-subtle)]"
              style={{ gridTemplateColumns: `repeat(${heatmap.cols}, minmax(0, 1fr))` }}
            >
              {heatmap.cells.map((cell) => {
                const alpha = cell.intensity > 0 ? 0.25 + cell.intensity * 0.7 : 0.04;
                const bg =
                  cell.intensity > 0.65
                    ? `rgba(239, 68, 68, ${alpha})`
                    : cell.intensity > 0.25
                    ? `rgba(249, 115, 22, ${alpha})`
                    : cell.intensity > 0
                    ? `rgba(56, 189, 248, ${alpha})`
                    : "rgba(255, 255, 255, 0.03)";
                return (
                  <div
                    key={`${cell.row}-${cell.col}`}
                    style={{ backgroundColor: bg }}
                    title={`Zone (${cell.col},${cell.row}): ${cell.count} events, risk sum ${cell.risk_sum}`}
                    className="aspect-square rounded-sm flex items-center justify-center text-[10px] font-mono text-white/90 tnum"
                  >
                    {cell.count > 0 ? cell.count : ""}
                  </div>
                );
              })}
            </div>
          )}
        </div>

        <div className="surface-panel rounded-lg p-4 space-y-3">
          <div className="text-sm font-semibold text-[var(--text-primary)]">Interaction classification</div>
          <div className="h-56">
            {typeSummary.length === 0 ? (
              <div className="h-full flex items-center justify-center text-xs text-[var(--text-muted)]">
                No near-miss incidents recorded yet. Process a sample clip in Command Centre.
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={typeSummary}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                  <XAxis dataKey="type" stroke="#6B7280" fontSize={10} />
                  <YAxis stroke="#6B7280" fontSize={10} allowDecimals={false} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#11151C",
                      borderColor: "#2D3648",
                      fontSize: "12px",
                    }}
                  />
                  <Bar dataKey="count" fill="#2563EB" radius={[3, 3, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>
      </div>

      <div className="grid lg:grid-cols-[minmax(0,2fr)_minmax(0,1fr)] gap-5 items-start">
        <div className="surface-panel rounded-lg overflow-hidden">
          <div className="px-4 py-3 border-b border-[var(--border-subtle)] text-sm font-semibold text-[var(--text-primary)] tnum">
            Incident records ({incidents.length})
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-[var(--bg-inset)] text-[var(--text-muted)] border-b border-[var(--border-subtle)]">
                <tr>
                  <th className="py-2.5 px-4 font-medium">Incident ID</th>
                  <th className="py-2.5 px-4 font-medium">Actors</th>
                  <th className="py-2.5 px-4 font-medium">Pattern</th>
                  <th className="py-2.5 px-4 font-medium">Risk</th>
                  <th className="py-2.5 px-4 font-medium">Corridor</th>
                  <th className="py-2.5 px-4 font-medium">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border-subtle)] tnum">
                {incidents.map((inc) => (
                  <tr
                    key={inc.incident_id}
                    onClick={() => setSelected(inc)}
                    className={`cursor-pointer transition-colors hover:bg-[var(--bg-elevated)]/50 ${
                      selected?.incident_id === inc.incident_id ? "bg-[var(--accent-primary-soft)]" : ""
                    }`}
                  >
                    <td className="py-2.5 px-4 font-mono text-[var(--accent-sky)]">
                      {inc.incident_id}
                      {inc.is_demo_event && (
                        <span className="ml-1.5 text-[10px] px-1 py-0.5 rounded bg-[var(--bg-elevated)] text-[var(--text-muted)]">
                          Sample
                        </span>
                      )}
                    </td>
                    <td className="py-2.5 px-4 capitalize">
                      {inc.primary_actor_class} vs {inc.secondary_actor_class}
                    </td>
                    <td className="py-2.5 px-4">{inc.interaction_type.replace(/_/g, " ")}</td>
                    <td className="py-2.5 px-4 font-mono font-semibold text-[var(--risk-high)]">
                      {inc.peak_risk_score} ({inc.risk_level})
                    </td>
                    <td className="py-2.5 px-4 text-[var(--text-secondary)]">{inc.road_segment}</td>
                    <td className="py-2.5 px-4">
                      {inc.acknowledged ? (
                        <span className="text-[var(--risk-low)]">Reviewed</span>
                      ) : (
                        <span className="text-[var(--risk-med)]">Open</span>
                      )}
                    </td>
                  </tr>
                ))}
                {incidents.length === 0 && (
                  <tr>
                    <td colSpan={6} className="py-8 text-center text-[var(--text-muted)]">
                      No near-miss records match the current filters.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

        <div className="surface-panel rounded-lg p-4 space-y-3">
          <div className="text-sm font-semibold text-[var(--text-primary)]">Case dossier</div>
          {selected ? (
            <div className="space-y-3 text-xs">
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono font-semibold text-[var(--text-primary)] text-sm">
                  {selected.incident_id}
                </span>
                <span className="px-2 py-0.5 rounded bg-[#EF4444]/15 text-[#FCA5A5] font-medium tnum">
                  {selected.risk_level} ({selected.peak_risk_score})
                </span>
              </div>
              <div className="text-[var(--text-secondary)]">
                <div>{selected.location_name}</div>
                <div className="text-[var(--text-muted)] font-mono mt-0.5 tnum">
                  TTC: {selected.min_ttc_sec !== null ? `${selected.min_ttc_sec}s` : "N/A"} | Closing:{" "}
                  {selected.closing_speed_px_s} px/s
                </div>
              </div>
              <div className="pt-2.5 border-t border-[var(--border-subtle)]">
                <div className="text-[var(--text-secondary)] font-medium mb-1">Contributing factors</div>
                <ul className="space-y-1 text-[var(--text-primary)]">
                  {selected.reasons_json.map((r, i) => (
                    <li key={i}>• {r}</li>
                  ))}
                </ul>
              </div>
              <div className="pt-2.5 border-t border-[var(--border-subtle)]">
                <div className="text-[var(--text-secondary)] font-medium mb-1">Recommended interventions</div>
                <ul className="space-y-1 text-[var(--accent-sky)]">
                  {selected.recommendations_json.map((r, i) => (
                    <li key={i}>→ {r}</li>
                  ))}
                </ul>
              </div>
              <button
                type="button"
                onClick={() => void handleAck(selected)}
                className="btn-press w-full py-2 rounded-md bg-[var(--accent-primary)] hover:bg-[var(--accent-primary-hover)] text-white font-medium flex items-center justify-center gap-1.5"
              >
                <CheckCircle2 className="w-4 h-4" />
                {selected.acknowledged ? "Reopen incident" : "Acknowledge incident"}
              </button>
            </div>
          ) : (
            <div className="text-xs text-[var(--text-muted)]">Select an incident row to inspect its evidence.</div>
          )}
        </div>
      </div>
    </div>
  );
}
