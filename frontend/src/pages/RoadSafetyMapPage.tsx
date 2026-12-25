import { useEffect, useState } from "react";
import { MapContainer, TileLayer, CircleMarker, Popup } from "react-leaflet";
import { api } from "../services/api";
import { useApp } from "../context/AppContext";
import type { BlackSpot, NearMissIncident } from "../types";

export function RoadSafetyMapPage() {
  const { cameras } = useApp();
  const [incidents, setIncidents] = useState<NearMissIncident[]>([]);
  const [blackSpots, setBlackSpots] = useState<BlackSpot[]>([]);
  const [riskFilter, setRiskFilter] = useState("");

  useEffect(() => {
    Promise.all([api.getIncidents({ risk_level: riskFilter || undefined }), api.getBlackSpots()]).then(([incs, bs]) => {
      setIncidents(incs);
      setBlackSpots(bs.black_spots);
    });
  }, [riskFilter]);

  const center: [number, number] =
    incidents.length > 0
      ? [incidents[0].latitude, incidents[0].longitude]
      : cameras.length > 0
      ? [cameras[0].latitude, cameras[0].longitude]
      : [12.9177, 77.6238];

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-4 pb-3 border-b border-[var(--border-subtle)]">
        <div>
          <h1 className="text-xl font-semibold text-[var(--text-primary)]">Corridor GIS &amp; black spot explorer</h1>
          <p className="text-xs text-[var(--text-secondary)] mt-0.5">
            Geo-spatial distribution of active edge cameras, near-miss events, and clustered black spot corridors.
          </p>
        </div>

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
      </div>

      <div className="grid lg:grid-cols-[minmax(0,2fr)_minmax(0,1fr)] gap-5">
        <div className="surface-panel rounded-lg overflow-hidden h-[500px]">
          <MapContainer center={center} zoom={11} className="w-full h-full z-0">
            <TileLayer
              attribution="&copy; OpenStreetMap contributors"
              url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
            />
            {cameras.map((cam) => (
              <CircleMarker
                key={cam.id}
                center={[cam.latitude, cam.longitude]}
                radius={7}
                pathOptions={{ color: "#38BDF8", fillColor: "#38BDF8", fillOpacity: 0.8 }}
              >
                <Popup>
                  <div className="text-xs text-slate-900">
                    <strong>{cam.id}</strong>: {cam.name}
                    <br />
                    {cam.road_segment}
                  </div>
                </Popup>
              </CircleMarker>
            ))}

            {blackSpots.map((bs) => (
              <CircleMarker
                key={bs.black_spot_id}
                center={[bs.latitude, bs.longitude]}
                radius={16 + bs.incident_count * 3}
                pathOptions={{ color: "#EF4444", fillColor: "#EF4444", fillOpacity: 0.25 }}
              >
                <Popup>
                  <div className="text-xs text-slate-900">
                    <strong>
                      {bs.black_spot_id} — {bs.road_segment}
                    </strong>
                    <br />
                    Incidents: {bs.incident_count} | Severity Index: {bs.severity_index}
                    <br />
                    Action: {bs.recommended_action}
                  </div>
                </Popup>
              </CircleMarker>
            ))}

            {incidents.map((inc) => (
              <CircleMarker
                key={inc.incident_id}
                center={[inc.latitude, inc.longitude]}
                radius={6}
                pathOptions={{
                  color: inc.risk_level === "CRITICAL" ? "#EF4444" : "#F97316",
                  fillColor: inc.risk_level === "CRITICAL" ? "#EF4444" : "#F97316",
                  fillOpacity: 0.9,
                }}
              >
                <Popup>
                  <div className="text-xs text-slate-900">
                    <strong>{inc.incident_id}</strong> ({inc.risk_level})
                    <br />
                    {inc.primary_actor_class} vs {inc.secondary_actor_class}
                    <br />
                    Risk: {inc.peak_risk_score}/100
                  </div>
                </Popup>
              </CircleMarker>
            ))}
          </MapContainer>
        </div>

        <div className="surface-panel rounded-lg overflow-hidden flex flex-col max-h-[500px]">
          <div className="px-4 py-3 border-b border-[var(--border-subtle)] text-sm font-semibold text-[var(--text-primary)] tnum">
            Black spot priority queue ({blackSpots.length})
          </div>
          <div className="p-4 overflow-y-auto flex-1">
            {blackSpots.length === 0 ? (
              <div className="text-xs text-[var(--text-secondary)]">
                No black spots clustered yet. Run video analysis in Command Centre to generate spatial incident clusters.
              </div>
            ) : (
              <div className="divide-y divide-[var(--border-subtle)]">
                {blackSpots.map((bs) => (
                  <div key={bs.black_spot_id} className="py-3 first:pt-0 space-y-1.5 text-xs">
                    <div className="flex items-center justify-between">
                      <span className="font-mono font-semibold text-[var(--risk-crit)]">{bs.black_spot_id}</span>
                      <span className="font-mono text-[var(--text-primary)] tnum">
                        Severity {bs.severity_index}/100
                      </span>
                    </div>
                    <div className="font-medium text-[var(--text-primary)]">{bs.road_segment}</div>
                    <div className="text-[var(--text-secondary)] tnum">
                      {bs.incident_count} incidents ({bs.critical_count} critical) •{" "}
                      {bs.dominant_interaction.replace(/_/g, " ")}
                    </div>
                    <div className="text-[var(--accent-sky)]">→ {bs.recommended_action}</div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
