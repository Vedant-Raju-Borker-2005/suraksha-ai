import { useEffect, useState } from "react";
import type { ReactNode } from "react";
import { NavLink, useLocation } from "react-router-dom";
import {
  Activity,
  AlertTriangle,
  BarChart3,
  ChevronLeft,
  ChevronRight,
  Crosshair,
  LayoutDashboard,
  Map as MapIcon,
  Menu,
  Radio,
  Search,
  Settings as SettingsIcon,
  Sliders,
  Volume2,
  VolumeX,
  X,
} from "lucide-react";
import { useApp } from "../context/AppContext";
import { CommandPalette } from "./ui/command-palette";

const NAV_GROUPS = [
  {
    group: "Operations",
    items: [
      { to: "/", label: "Overview", icon: LayoutDashboard },
      { to: "/command-centre", label: "Command Centre", icon: Radio },
      { to: "/collision-intelligence", label: "Trajectory Intel", icon: Crosshair },
    ],
  },
  {
    group: "Intelligence",
    items: [
      { to: "/near-miss-analytics", label: "Near-Miss Ledger", icon: AlertTriangle },
      { to: "/simulator", label: "What-If Studio", icon: Sliders },
      { to: "/safety-map", label: "Corridor Map", icon: MapIcon },
    ],
  },
  {
    group: "Governance",
    items: [
      { to: "/authority", label: "Authority Reports", icon: BarChart3 },
      { to: "/settings", label: "System Config", icon: SettingsIcon },
    ],
  },
];

const PAGE_TITLES: Record<string, string> = {
  "/": "Overview",
  "/command-centre": "Live Operations & Video Analytics",
  "/collision-intelligence": "Trajectory & Collision Kinematics",
  "/near-miss-analytics": "Near-Miss Investigation Ledger",
  "/simulator": "Counterfactual What-If Studio",
  "/safety-map": "Corridor GIS & Black Spot Explorer",
  "/authority": "Authority Safety & Compliance Reports",
  "/settings": "System Configuration & Benchmarks",
};

export function Layout({ children }: { children: ReactNode }) {
  const { audioEnabled, setAudioEnabled, role, switchRole, overview } = useApp();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(false);
  const [paletteOpen, setPaletteOpen] = useState(false);
  const location = useLocation();

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setPaletteOpen((v) => !v);
      } else if (e.key === "Escape") {
        setPaletteOpen(false);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  const currentTitle = PAGE_TITLES[location.pathname] ?? "Workspace";

  return (
    <div className="min-h-screen bg-[var(--bg-canvas)] text-[var(--text-primary)] flex">
      <CommandPalette open={paletteOpen} onClose={() => setPaletteOpen(false)} />

      {/* Desktop Left Application Sidebar */}
      <aside
        className={`hidden lg:flex flex-col shrink-0 border-r border-[var(--border-subtle)] bg-[var(--bg-chrome)] sticky top-0 h-screen transition-[width] duration-150 ${
          collapsed ? "w-[68px]" : "w-[236px]"
        }`}
      >
        <div className="h-14 px-4 border-b border-[var(--border-subtle)] flex items-center justify-between gap-2">
          <NavLink to="/" className="flex items-center gap-2.5 min-w-0">
            <img
              src="/logo.png"
              alt="Suraksha AI logo"
              className="w-7 h-7 rounded-md object-contain shrink-0"
            />
            {!collapsed && (
              <div className="min-w-0">
                <div className="font-semibold text-sm text-[var(--text-primary)] truncate">Suraksha AI</div>
                <div className="text-[11px] text-[var(--text-muted)] truncate">Road Safety Suite</div>
              </div>
            )}
          </NavLink>

          <button
            type="button"
            onClick={() => setCollapsed(!collapsed)}
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            className="btn-press p-1 rounded text-[var(--text-muted)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-elevated)]"
          >
            {collapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
          </button>
        </div>

        <nav aria-label="Primary sidebar" className="flex-1 overflow-y-auto px-2.5 py-4 space-y-5">
          {NAV_GROUPS.map((section) => (
            <div key={section.group} className="space-y-1">
              {!collapsed && (
                <div className="px-2.5 pb-1 text-[11px] font-medium text-[var(--text-muted)]">{section.group}</div>
              )}
              {section.items.map(({ to, label, icon: Icon }) => (
                <NavLink
                  key={to}
                  to={to}
                  end={to === "/"}
                  title={collapsed ? label : undefined}
                  className={({ isActive }) =>
                    `flex items-center gap-2.5 px-2.5 py-2 rounded-md text-[13px] font-medium transition-colors duration-150 ${
                      isActive
                        ? "bg-[var(--accent-primary-soft)] text-white border border-[#2563EB]/35"
                        : "text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-elevated)]/70 border border-transparent"
                    }`
                  }
                >
                  {({ isActive }) => (
                    <>
                      <Icon
                        className={`w-4 h-4 shrink-0 ${
                          isActive ? "text-[var(--accent-sky)]" : "text-[var(--text-muted)]"
                        }`}
                      />
                      {!collapsed && <span className="truncate">{label}</span>}
                    </>
                  )}
                </NavLink>
              ))}
            </div>
          ))}
        </nav>

        <div className="p-3 border-t border-[var(--border-subtle)] text-[11px] text-[var(--text-muted)]">
          {collapsed ? (
            <div className="flex justify-center" title="CPU-ONNX Offline Runtime">
              <Activity className="w-4 h-4 text-[var(--risk-low)]" />
            </div>
          ) : (
            <div className="flex items-center justify-between">
              <span className="flex items-center gap-1.5 text-[var(--text-secondary)]">
                <Activity className="w-3.5 h-3.5 text-[var(--risk-low)]" />
                CPU-ONNX Edge
              </span>
              <span className="font-mono tnum">{overview ? `${overview.active_cameras} active` : "Ready"}</span>
            </div>
          )}
        </div>
      </aside>

      {/* Main Content Shell */}
      <div className="flex-1 min-w-0 flex flex-col">
        <header className="sticky top-0 z-30 h-14 border-b border-[var(--border-subtle)] bg-[var(--bg-chrome)]/95 backdrop-blur-sm px-4 sm:px-6 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3 min-w-0">
            <button
              type="button"
              onClick={() => setMobileOpen(!mobileOpen)}
              className="lg:hidden btn-press p-1.5 rounded-md bg-[var(--bg-surface)] border border-[var(--border-subtle)] text-[var(--text-secondary)]"
              aria-label="Toggle navigation"
            >
              {mobileOpen ? <X className="w-4 h-4" /> : <Menu className="w-4 h-4" />}
            </button>

            <div className="flex items-center gap-2 text-xs text-[var(--text-muted)] min-w-0">
              <span className="hidden sm:inline font-medium text-[var(--text-secondary)]">Suraksha</span>
              <span className="hidden sm:inline">/</span>
              <span className="font-medium text-[var(--text-primary)] truncate">{currentTitle}</span>
            </div>
          </div>

          <div className="flex items-center gap-2.5 shrink-0">
            <button
              type="button"
              onClick={() => setPaletteOpen(true)}
              aria-label="Open command bar"
              className="btn-press hidden sm:inline-flex items-center gap-2 px-2.5 py-1.5 rounded-md bg-[var(--bg-surface)] border border-[var(--border-subtle)] text-xs text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:border-[var(--border-hover)]"
            >
              <Search className="w-3.5 h-3.5 text-[var(--text-muted)]" />
              <span>Quick jump</span>
              <kbd className="kbd-chip">⌘K</kbd>
            </button>

            <select
              aria-label="Active RBAC Role"
              value={role}
              onChange={(e) => void switchRole(e.target.value as "viewer" | "operator" | "authority")}
              className="bg-[var(--bg-surface)] border border-[var(--border-subtle)] rounded-md px-2.5 py-1.5 text-xs text-[var(--text-primary)] hover:border-[var(--border-hover)]"
            >
              <option value="authority">Role: Authority</option>
              <option value="operator">Role: Operator</option>
              <option value="viewer">Role: Viewer</option>
            </select>

            <button
              type="button"
              onClick={() => setAudioEnabled(!audioEnabled)}
              className="btn-press p-1.5 rounded-md bg-[var(--bg-surface)] border border-[var(--border-subtle)] text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:border-[var(--border-hover)]"
              title={audioEnabled ? "Mute warning audio" : "Enable warning audio"}
              aria-label={audioEnabled ? "Mute warning audio" : "Enable warning audio"}
            >
              {audioEnabled ? (
                <Volume2 className="w-4 h-4 text-[var(--accent-sky)]" />
              ) : (
                <VolumeX className="w-4 h-4" />
              )}
            </button>
          </div>
        </header>

        {/* Mobile Nav Drawer */}
        {mobileOpen && (
          <div className="lg:hidden border-b border-[var(--border-subtle)] bg-[var(--bg-chrome)] px-4 py-3 grid grid-cols-2 sm:grid-cols-4 gap-1.5">
            {NAV_GROUPS.flatMap((g) => g.items).map(({ to, label, icon: Icon }) => (
              <NavLink
                key={to}
                to={to}
                end={to === "/"}
                onClick={() => setMobileOpen(false)}
                className={({ isActive }) =>
                  `flex items-center gap-2 px-2.5 py-2 rounded-md text-xs font-medium ${
                    isActive
                      ? "bg-[var(--accent-primary-soft)] text-white border border-[#2563EB]/35"
                      : "text-[var(--text-secondary)] bg-[var(--bg-surface)]"
                  }`
                }
              >
                <Icon className="w-3.5 h-3.5" />
                <span>{label}</span>
              </NavLink>
            ))}
          </div>
        )}

        <main className="flex-1 w-full max-w-[1320px] mx-auto px-4 sm:px-6 py-6">{children}</main>

        <footer className="border-t border-[var(--border-subtle)] py-3.5 px-6 flex flex-wrap items-center justify-between gap-2 text-xs text-[var(--text-muted)]">
          <span>Suraksha AI • Local CPU-ONNX Traffic Collision Prevention</span>
          <span>Model-based kinematic estimates only; verify calibration before field enforcement.</span>
        </footer>
      </div>
    </div>
  );
}
