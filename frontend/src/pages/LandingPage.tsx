import { useState } from "react";
import { Link } from "react-router-dom";
import { AnimatePresence, motion } from "framer-motion";
import { ArrowRight, CheckCircle2, Cpu, Eye, Radio, ShieldAlert, Sliders } from "lucide-react";
import { useApp } from "../context/AppContext";
import { NumberTicker } from "../components/ui/number-ticker";

const APPEARANCES = [
  {
    id: "crosswalk",
    label: "01 Crosswalk",
    title: "Urban Crosswalk VRU Protection",
    camera: "CAM-BLR-01",
    image: "/images/scene-crosswalk.jpg",
    tag: "Pedestrian & two-wheeler CPA",
    summary:
      "Elevated roadside inference tracks approaching scooters and crossing pedestrians simultaneously, scoring stopping-distance deficits before the crosswalk zone.",
    specs: [
      { k: "Primary risk", v: "Pedestrian crossing conflict" },
      { k: "Calibration", v: "22.0 px/m (metric TTC)" },
      { k: "VRU priority", v: "+25% protection weighting" },
    ],
    route: "/command-centre",
    cta: "Run crosswalk clip",
  },
  {
    id: "junction",
    label: "02 Night Junction",
    title: "Low-Light Intersection Monitoring",
    camera: "CAM-PUN-02",
    image: "/images/hero-junction.jpg",
    tag: "Dusk & wet-asphalt resilience",
    summary:
      "Two-stage Kalman ByteTracking bridges brief headlight glare and partial occlusions, preserving persistent IDs across multi-road-user intersections.",
    specs: [
      { k: "Tracker", v: "6-DOF Kalman + Hungarian IoU" },
      { k: "Horizon", v: "2.5s trajectory + uncertainty cone" },
      { k: "Near-miss trigger", v: ">= 60 risk for >= 2 frames" },
    ],
    route: "/collision-intelligence",
    cta: "Inspect trajectories",
  },
  {
    id: "corridor",
    label: "03 Arterial Flow",
    title: "Parallel Multi-Lane Filtering",
    camera: "CAM-DEL-04",
    image: "/images/scene-corridor.jpg",
    tag: "Zero proximity-only false alarms",
    summary:
      "Vehicles and two-wheelers moving in parallel adjacent lanes with matching velocity vectors stay LOW risk—suppressing naive proximity false alerts.",
    specs: [
      { k: "Heading guard", v: "|Δθ| < 22° & closing < 18 px/s" },
      { k: "Self-pair guard", v: "Excludes co-moving rider on bike" },
      { k: "Measured baseline", v: "5.0/100 LOW (0 false positives)" },
    ],
    route: "/near-miss-analytics",
    cta: "View near-miss ledger",
  },
  {
    id: "hardware",
    label: "04 Edge Sensor",
    title: "Offline CPU-ONNX Roadside Node",
    camera: "EDGE-CPU-NODE",
    image: "/images/edge-hardware.jpg",
    tag: "Zero cloud GPU dependency",
    summary:
      "Runs YOLOv8n ONNX Runtime locally at 18–30 ms per frame on standard CPUs with toggleable face/plate redaction and optional ESP32 hardware alerts.",
    specs: [
      { k: "Inference engine", v: "ONNX Runtime CPUExecutionProvider" },
      { k: "Privacy", v: "On-device face & plate blur" },
      { k: "Hardware bridge", v: "Optional ESP32 LED + buzzer webhook" },
    ],
    route: "/settings",
    cta: "Configure edge node",
  },
];

const EDITORIAL_EASE = [0.22, 1, 0.36, 1] as const;

export function LandingPage() {
  const { overview, cameras } = useApp();
  const [selectedIdx, setSelectedIdx] = useState(0);
  const current = APPEARANCES[selectedIdx];

  return (
    <div className="space-y-8">
      {/* MotionSites-Inspired Full-Bleed Photographic Dark Hero + Telemetry Footer */}
      <motion.section
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.7, ease: EDITORIAL_EASE }}
        className="relative rounded-2xl overflow-hidden border border-[var(--border-subtle)] bg-[#0A0A0A]"
      >
        {/* Background Editorial Photography + Seamless Directional Dark Vignette */}
        <div className="relative min-h-[430px] flex flex-col justify-between">
          <img
            src="/images/hero-junction.jpg"
            alt="Urban intersection monitored for two-wheeler and pedestrian safety"
            className="absolute inset-0 w-full h-full object-cover object-center"
          />
          <div
            aria-hidden="true"
            className="absolute inset-0"
            style={{
              background:
                "linear-gradient(90deg, #090B0E 0%, rgba(9,11,14,0.88) 44%, rgba(9,11,14,0.28) 100%), linear-gradient(180deg, rgba(9,11,14,0.45) 0%, transparent 32%, #090B0E 100%)",
            }}
          />

          {/* Hero Content */}
          <div className="relative z-10 p-6 sm:p-10 max-w-2xl space-y-5 pt-10 sm:pt-12">
            <motion.div
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.55, delay: 0.08, ease: EDITORIAL_EASE }}
              className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/[0.08] border border-white/[0.12] text-xs font-medium text-[#E5E7EB] backdrop-blur-sm"
            >
              Predictive road safety platform
            </motion.div>

            <motion.h1
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.65, delay: 0.16, ease: EDITORIAL_EASE }}
              className="text-3xl sm:text-5xl font-bold text-[#F5F5F5] tracking-[-0.03em] leading-[1.06]"
            >
              Collision prevention{" "}
              <span className="italic font-semibold text-[#93C5FD]">before</span> the moment of impact.
            </motion.h1>

            <motion.p
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.65, delay: 0.24, ease: EDITORIAL_EASE }}
              className="text-sm sm:text-[15px] text-[#D1D5DB] leading-relaxed max-w-[54ch]"
            >
              Built to protect two-wheeler riders and pedestrians through real-time CPU trajectory forecasting,
              explainable collision alerts, and automated near-miss black-spot discovery.
            </motion.p>

            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.65, delay: 0.3, ease: EDITORIAL_EASE }}
              className="flex flex-wrap items-center gap-3 pt-1"
            >
              <Link
                to="/command-centre"
                className="pill-cta-white inline-flex items-center gap-2 px-5 py-2.5 text-xs sm:text-sm font-semibold"
              >
                Open Command Centre
                <ArrowRight className="w-4 h-4" />
              </Link>
              <Link
                to="/simulator"
                className="btn-press inline-flex items-center gap-2 px-5 py-2.5 rounded-full bg-white/[0.06] hover:bg-white/[0.11] border border-white/[0.14] text-xs sm:text-sm font-medium text-[#F5F5F5] backdrop-blur-sm"
              >
                What-If Studio
              </Link>
            </motion.div>
          </div>

          {/* Dunelight-Style Anchored 4-Column Live Telemetry Footer */}
          <div className="relative z-10 border-t border-white/[0.08] bg-[#090B0E]/80 backdrop-blur-md grid grid-cols-2 lg:grid-cols-4 divide-y lg:divide-y-0 lg:divide-x divide-white/[0.08]">
            <div className="px-6 py-4">
              <div className="text-[11px] text-[var(--text-secondary)]">Edge camera nodes</div>
              <div className="mt-1 text-xl font-semibold font-mono text-white tnum">
                {overview ? `${overview.active_cameras}/${overview.total_cameras}` : "4/4"}
              </div>
            </div>
            <div className="px-6 py-4">
              <div className="text-[11px] text-[var(--text-secondary)]">Mean CPU inference</div>
              <div className="mt-1 text-xl font-semibold font-mono text-white tnum">
                {overview && overview.avg_inference_latency_ms > 0 ? `${overview.avg_inference_latency_ms} ms` : "24.9 ms"}
              </div>
            </div>
            <div className="px-6 py-4">
              <div className="text-[11px] text-[var(--text-secondary)]">Near-misses logged</div>
              <div className="mt-1 text-xl font-semibold font-mono text-[var(--risk-med)] tnum">
                <NumberTicker value={overview?.total_near_misses ?? 0} />
              </div>
            </div>
            <div className="px-6 py-4">
              <div className="text-[11px] text-[var(--text-secondary)]">VRU exposure share</div>
              <div className="mt-1 text-xl font-semibold font-mono text-[var(--accent-sky)] tnum">
                {overview ? `${overview.vru_share_pct}%` : "0%"}
              </div>
            </div>
          </div>
        </div>
      </motion.section>

      {/* MotionSites-Inspired Asymmetric Split Showcase + "Appearances" Environment Switcher */}
      <section className="grid lg:grid-cols-[minmax(0,1.75fr)_minmax(0,1fr)] gap-5 items-stretch">
        {/* Left: Animated Photographic Stage */}
        <div className="relative rounded-2xl overflow-hidden border border-[var(--border-subtle)] bg-[#0A0A0A] min-h-[340px] sm:min-h-[400px] flex flex-col justify-end">
          <AnimatePresence mode="wait">
            <motion.img
              key={current.id}
              src={current.image}
              alt={current.title}
              initial={{ opacity: 0, scale: 1.03 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.45, ease: EDITORIAL_EASE }}
              className="absolute inset-0 w-full h-full object-cover"
            />
          </AnimatePresence>
          <div
            aria-hidden="true"
            className="absolute inset-0"
            style={{
              background: "linear-gradient(180deg, rgba(10,10,10,0.12) 0%, rgba(10,10,10,0.86) 100%)",
            }}
          />

          <div className="relative z-10 p-6 flex flex-wrap items-end justify-between gap-4">
            <div className="space-y-1">
              <span className="inline-block px-2.5 py-0.5 rounded-full bg-white/[0.10] border border-white/[0.14] text-[11px] font-mono text-white">
                {current.camera} • {current.tag}
              </span>
              <h2 className="text-xl sm:text-2xl font-semibold text-white">{current.title}</h2>
            </div>

            <Link
              to={current.route}
              className="pill-cta-white inline-flex items-center gap-1.5 px-4 py-2 text-xs font-semibold shrink-0"
            >
              {current.cta}
              <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>
        </div>

        {/* Right: Elevated Inspector & Thumbnail Variant Grid */}
        <div className="surface-panel rounded-2xl p-5 flex flex-col justify-between gap-5">
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium text-[var(--text-secondary)]">Operational environments</span>
              <span className="text-xs font-mono text-[var(--text-muted)] tnum">{selectedIdx + 1} / 4</span>
            </div>

            <p className="text-xs text-[var(--text-secondary)] leading-relaxed">{current.summary}</p>

            <dl className="divide-y divide-[var(--border-subtle)] border-t border-b border-[var(--border-subtle)] text-xs">
              {current.specs.map((row) => (
                <div key={row.k} className="py-2 flex items-center justify-between gap-3">
                  <dt className="text-[var(--text-muted)]">{row.k}</dt>
                  <dd className="font-mono text-[var(--text-primary)] text-right tnum">{row.v}</dd>
                </div>
              ))}
            </dl>
          </div>

          <div className="space-y-2.5">
            <div className="text-xs font-medium text-[var(--text-secondary)]">Switch scenario view</div>
            <div className="grid grid-cols-2 gap-2.5">
              {APPEARANCES.map((item, idx) => {
                const active = idx === selectedIdx;
                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => setSelectedIdx(idx)}
                    className={`group relative rounded-xl overflow-hidden aspect-[16/10] border text-left transition-colors ${
                      active
                        ? "border-white ring-1 ring-white/40"
                        : "border-[var(--border-subtle)] hover:border-[var(--border-hover)]"
                    }`}
                  >
                    <img
                      src={item.image}
                      alt={item.label}
                      className="w-full h-full object-cover img-zoom-hover"
                    />
                    <div
                      aria-hidden="true"
                      className="absolute inset-0 bg-gradient-to-t from-black/85 via-black/25 to-transparent"
                    />
                    <span className="absolute bottom-1.5 left-2 right-2 text-[11px] font-medium text-white truncate">
                      {item.label}
                    </span>
                  </button>
                );
              })}
            </div>
          </div>
        </div>
      </section>

      {/* Systema-Inspired 3-Column Visual Feature Grid */}
      <section className="grid md:grid-cols-3 gap-5">
        <Link
          to="/command-centre"
          className="group surface-panel surface-panel-hover rounded-2xl overflow-hidden flex flex-col"
        >
          <div className="relative h-40 overflow-hidden bg-[#0A0A0A]">
            <img
              src="/images/scene-crosswalk.jpg"
              alt="Real-time road user detection and tracking"
              className="w-full h-full object-cover img-zoom-hover"
            />
            <div className="absolute inset-0 bg-gradient-to-t from-[var(--bg-surface)] via-transparent to-transparent" />
          </div>
          <div className="p-5 space-y-1.5">
            <div className="flex items-center gap-2 text-xs font-medium text-[var(--accent-sky)]">
              <Eye className="w-3.5 h-3.5" />
              Detection &amp; Tracking
            </div>
            <h3 className="text-sm font-semibold text-[var(--text-primary)]">
              Persistent two-wheeler &amp; pedestrian tracking
            </h3>
            <p className="text-xs text-[var(--text-secondary)] leading-relaxed">
              CPU-ready YOLOv8n ONNX detection paired with 6-DOF Kalman filtering across video uploads, demos, and live
              webcam feeds.
            </p>
          </div>
        </Link>

        <Link
          to="/near-miss-analytics"
          className="group surface-panel surface-panel-hover rounded-2xl overflow-hidden flex flex-col"
        >
          <div className="relative h-40 overflow-hidden bg-[#0A0A0A]">
            <img
              src="/images/scene-corridor.jpg"
              alt="Near-miss spatial conflict analytics"
              className="w-full h-full object-cover img-zoom-hover"
            />
            <div className="absolute inset-0 bg-gradient-to-t from-[var(--bg-surface)] via-transparent to-transparent" />
          </div>
          <div className="p-5 space-y-1.5">
            <div className="flex items-center gap-2 text-xs font-medium text-[var(--risk-med)]">
              <ShieldAlert className="w-3.5 h-3.5" />
              Near-Miss Intelligence
            </div>
            <h3 className="text-sm font-semibold text-[var(--text-primary)]">
              Discover high-risk black spots before crashes
            </h3>
            <p className="text-xs text-[var(--text-secondary)] leading-relaxed">
              Automatically logs close interactions that resolve without impact, generating 12×8 conflict heatmaps and
              corridor safety scores.
            </p>
          </div>
        </Link>

        <Link
          to="/settings"
          className="group surface-panel surface-panel-hover rounded-2xl overflow-hidden flex flex-col"
        >
          <div className="relative h-40 overflow-hidden bg-[#0A0A0A]">
            <img
              src="/images/edge-hardware.jpg"
              alt="Offline edge AI roadside vision hardware"
              className="w-full h-full object-cover img-zoom-hover"
            />
            <div className="absolute inset-0 bg-gradient-to-t from-[var(--bg-surface)] via-transparent to-transparent" />
          </div>
          <div className="p-5 space-y-1.5">
            <div className="flex items-center gap-2 text-xs font-medium text-[var(--risk-low)]">
              <Cpu className="w-3.5 h-3.5" />
              Edge &amp; Privacy-First
            </div>
            <h3 className="text-sm font-semibold text-[var(--text-primary)]">
              Local CPU inference with automated redaction
            </h3>
            <p className="text-xs text-[var(--text-secondary)] leading-relaxed">
              Zero cloud dependency, configurable face/plate Gaussian blur, auto-purge uploads, and optional ESP32
              LED/buzzer signaling.
            </p>
          </div>
        </Link>
      </section>

      {/* Monitored Corridors + Recent Sessions Split */}
      <section className="grid lg:grid-cols-2 gap-5 items-start">
        <div className="surface-panel rounded-xl overflow-hidden">
          <div className="px-4 py-3 border-b border-[var(--border-subtle)] flex items-center justify-between">
            <h2 className="text-sm font-semibold text-[var(--text-primary)]">Monitored corridor nodes</h2>
            <Link to="/safety-map" className="text-xs text-[var(--accent-sky)] hover:underline">
              Corridor GIS map →
            </Link>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-[var(--bg-inset)] text-[var(--text-muted)] border-b border-[var(--border-subtle)]">
                <tr>
                  <th className="py-2.5 px-4 font-medium">Node</th>
                  <th className="py-2.5 px-4 font-medium">Junction</th>
                  <th className="py-2.5 px-4 font-medium">Scale</th>
                  <th className="py-2.5 px-4 font-medium">State</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border-subtle)] tnum">
                {cameras.map((cam) => (
                  <tr key={cam.id} className="hover:bg-[var(--bg-elevated)]/40">
                    <td className="py-2.5 px-4 font-mono text-[var(--accent-sky)] whitespace-nowrap">{cam.id}</td>
                    <td className="py-2.5 px-4 text-[var(--text-primary)]">{cam.name}</td>
                    <td className="py-2.5 px-4 font-mono text-[var(--text-secondary)]">
                      {cam.is_calibrated ? `${cam.pixels_per_meter} px/m` : "Proxy"}
                    </td>
                    <td className="py-2.5 px-4">
                      <span className="inline-flex items-center gap-1 text-[11px] text-[var(--risk-low)]">
                        <CheckCircle2 className="w-3 h-3" />
                        {cam.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="surface-panel rounded-xl overflow-hidden">
          <div className="px-4 py-3 border-b border-[var(--border-subtle)] flex items-center justify-between">
            <h2 className="text-sm font-semibold text-[var(--text-primary)]">Recent analysis sessions</h2>
            <Link to="/command-centre" className="text-xs text-[var(--accent-sky)] hover:underline inline-flex items-center gap-1">
              <Radio className="w-3 h-3" />
              Command Centre
            </Link>
          </div>
          {overview && overview.recent_sessions.length > 0 ? (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-[var(--bg-inset)] text-[var(--text-muted)] border-b border-[var(--border-subtle)]">
                  <tr>
                    <th className="py-2.5 px-4 font-medium">Session</th>
                    <th className="py-2.5 px-4 font-medium">Source</th>
                    <th className="py-2.5 px-4 font-medium">Latency</th>
                    <th className="py-2.5 px-4 font-medium">Peak Risk</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--border-subtle)] tnum">
                  {overview.recent_sessions.slice(0, 5).map((s) => (
                    <tr key={s.session_id} className="hover:bg-[var(--bg-elevated)]/40">
                      <td className="py-2.5 px-4 font-mono text-[var(--accent-sky)]">{s.session_id}</td>
                      <td className="py-2.5 px-4 text-[var(--text-primary)] truncate max-w-[180px]">{s.source_name}</td>
                      <td className="py-2.5 px-4 font-mono text-[var(--text-secondary)]">{s.avg_latency_ms} ms</td>
                      <td className="py-2.5 px-4 font-mono font-semibold">
                        <span
                          className={
                            s.peak_risk_level === "CRITICAL"
                              ? "text-[var(--risk-crit)]"
                              : s.peak_risk_level === "HIGH"
                              ? "text-[var(--risk-high)]"
                              : "text-[var(--risk-low)]"
                          }
                        >
                          {s.peak_risk_score} ({s.peak_risk_level})
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="p-6 text-center text-xs text-[var(--text-muted)] space-y-2">
              <p>No sessions recorded yet. Run a scenario clip in Command Centre to populate live telemetry.</p>
              <Link to="/simulator" className="inline-flex items-center gap-1 text-[var(--accent-sky)] hover:underline">
                <Sliders className="w-3 h-3" />
                Or try What-If Studio
              </Link>
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
