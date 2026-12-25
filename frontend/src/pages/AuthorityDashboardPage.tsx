import { useEffect, useState } from "react";
import { PhoneCall, ShieldCheck } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { useApp } from "../context/AppContext";
import { api } from "../services/api";
import type { NearMissIncident } from "../types";
import { StatCard } from "../components/StatCard";

export function AuthorityDashboardPage() {
  const { overview, refreshAll } = useApp();
  const [incidents, setIncidents] = useState<NearMissIncident[]>([]);
  const [emergencySummary, setEmergencySummary] = useState<{
    incident_id: string;
    severity: string;
    actors: string;
    location: { name: string; road_segment: string };
    reasons: string[];
    recommended_contacts: Array<{ label: string; channel: string }>;
    dispatch_notice: string;
  } | null>(null);

  useEffect(() => {
    void refreshAll();
    api.getIncidents().then(setIncidents).catch(() => {});
  }, [refreshAll]);

  const openEmergencySummary = async (incidentId: string) => {
    const res = await api.getEmergencySummary(incidentId);
    setEmergencySummary(res);
  };

  return (
    <div className="space-y-5">
      <div className="pb-3 border-b border-[var(--border-subtle)]">
        <h1 className="text-xl font-semibold text-[var(--text-primary)]">Authority safety &amp; compliance reports</h1>
        <p className="text-xs text-[var(--text-secondary)] mt-0.5">
          Corridor Smart Safety Scores, historical incident trends, VRU exposure share, and civil engineering interventions.
        </p>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          label="Total road users"
          value={overview?.total_road_users_detected ?? 0}
          subtext={`${overview?.total_unique_tracks ?? 0} tracked entities`}
          accent="cyan"
        />
        <StatCard
          label="Near-miss incidents"
          value={overview?.total_near_misses ?? 0}
          subtext={`${overview?.critical_events ?? 0} critical`}
          accent="red"
        />
        <StatCard
          label="VRU exposure share"
          value={`${overview?.vru_share_pct ?? 0}%`}
          subtext={`${overview?.vru_incidents ?? 0} VRU near-misses`}
          accent="amber"
        />
        <StatCard
          label="Discovered black spots"
          value={overview?.black_spots.length ?? 0}
          subtext="Clustered high-risk zones"
          accent="blue"
        />
      </div>

      <div className="grid lg:grid-cols-2 gap-5">
        <div className="surface-panel rounded-lg p-4 space-y-3">
          <div className="text-sm font-semibold text-[var(--text-primary)]">Detected road user class distribution</div>
          <div className="h-56">
            {overview && overview.class_distribution.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={overview.class_distribution}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                  <XAxis dataKey="label" stroke="#6B7280" fontSize={11} />
                  <YAxis stroke="#6B7280" fontSize={11} />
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
            ) : (
              <div className="h-full flex items-center justify-center text-xs text-[var(--text-muted)]">
                No detections recorded yet.
              </div>
            )}
          </div>
        </div>

        <div className="surface-panel rounded-lg p-4 space-y-3">
          <div className="text-sm font-semibold text-[var(--text-primary)]">Time-based incident trends</div>
          <div className="h-56">
            {overview && overview.hourly_trends.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={overview.hourly_trends}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                  <XAxis dataKey="hour" stroke="#6B7280" fontSize={11} />
                  <YAxis stroke="#6B7280" fontSize={11} allowDecimals={false} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#11151C",
                      borderColor: "#2D3648",
                      fontSize: "12px",
                    }}
                  />
                  <Line type="monotone" dataKey="incidents" stroke="#38BDF8" strokeWidth={2} />
                  <Line type="monotone" dataKey="critical" stroke="#EF4444" strokeWidth={2} />
                </LineChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center text-xs text-[var(--text-muted)]">
                Hourly trends populate as near-misses are recorded.
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Corridor Safety Scorecards */}
      <div className="surface-panel rounded-lg overflow-hidden">
        <div className="px-4 py-3 border-b border-[var(--border-subtle)] flex items-center justify-between">
          <div className="text-sm font-semibold text-[var(--text-primary)] flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 text-[var(--accent-sky)]" />
            Corridor smart safety scores &amp; engineering recommendations
          </div>
          <span className="text-xs text-[var(--text-muted)]">100 = zero near-miss penalty</span>
        </div>

        <div className="grid md:grid-cols-2 divide-y md:divide-y-0 md:divide-x divide-[var(--border-subtle)]">
          {overview?.segment_safety_scores.map((seg) => (
            <div key={seg.road_segment} className="p-4 space-y-2.5 border-b border-[var(--border-subtle)]">
              <div className="flex items-center justify-between">
                <div>
                  <div className="font-semibold text-sm text-[var(--text-primary)]">{seg.road_segment}</div>
                  <div className="text-[11px] font-mono text-[var(--text-muted)] tnum">
                    {seg.camera_id} • {seg.incident_count} incidents
                  </div>
                </div>
                <div
                  className={`text-lg font-mono font-semibold tnum ${
                    seg.safety_score >= 80
                      ? "text-[var(--risk-low)]"
                      : seg.safety_score >= 55
                      ? "text-[var(--risk-med)]"
                      : "text-[var(--risk-crit)]"
                  }`}
                >
                  {seg.safety_score}/100
                </div>
              </div>
              <div className="w-full h-1.5 rounded-full bg-[var(--bg-inset)] overflow-hidden">
                <div
                  className={`h-full ${
                    seg.safety_score >= 80
                      ? "bg-[var(--risk-low)]"
                      : seg.safety_score >= 55
                      ? "bg-[var(--risk-med)]"
                      : "bg-[var(--risk-crit)]"
                  }`}
                  style={{ width: `${seg.safety_score}%` }}
                />
              </div>
              <ul className="text-xs text-[var(--text-secondary)] space-y-1 pt-1">
                {seg.recommendations.map((rec, i) => (
                  <li key={i}>• {rec}</li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      </div>

      {/* Emergency Escalation Summary */}
      <div className="surface-panel rounded-lg p-4 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="text-sm font-semibold text-[var(--text-primary)] flex items-center gap-2">
            <PhoneCall className="w-4 h-4 text-[var(--risk-crit)]" />
            Emergency escalation summary (advisory workflow)
          </div>
          {incidents.length > 0 && (
            <button
              type="button"
              onClick={() => void openEmergencySummary(incidents[0].incident_id)}
              className="btn-press px-3 py-1.5 rounded-md bg-[#EF4444]/15 border border-[#EF4444]/35 text-xs font-medium text-[#FCA5A5]"
            >
              Generate summary for {incidents[0].incident_id}
            </button>
          )}
        </div>

        {emergencySummary ? (
          <div className="bg-[var(--bg-inset)] border-l-2 border-l-[var(--risk-crit)] p-3.5 text-xs space-y-1.5">
            <div className="font-mono font-semibold text-[var(--text-primary)]">
              {emergencySummary.incident_id} • {emergencySummary.severity} • {emergencySummary.actors}
            </div>
            <div className="text-[var(--text-secondary)]">
              Location: {emergencySummary.location.name} ({emergencySummary.location.road_segment})
            </div>
            <div className="text-[var(--text-secondary)]">
              Contacts: {emergencySummary.recommended_contacts.map((c) => `${c.label}: ${c.channel}`).join(" | ")}
            </div>
            <div className="text-[var(--risk-med)] font-medium">{emergencySummary.dispatch_notice}</div>
          </div>
        ) : (
          <p className="text-xs text-[var(--text-secondary)]">
            Generate an operator-ready escalation brief for any recorded incident. Suraksha AI never claims automated
            emergency dispatch without an explicit authorized gateway.
          </p>
        )}
      </div>
    </div>
  );
}
