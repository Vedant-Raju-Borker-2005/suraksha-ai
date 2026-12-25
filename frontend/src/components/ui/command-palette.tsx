import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { AnimatePresence, motion } from "framer-motion";
import {
  AlertTriangle,
  BarChart3,
  Crosshair,
  LayoutDashboard,
  Map as MapIcon,
  Play,
  Radio,
  Search,
  Settings as SettingsIcon,
  Sliders,
  Volume2,
} from "lucide-react";
import { useApp } from "../../context/AppContext";

interface CommandPaletteProps {
  open: boolean;
  onClose: () => void;
}

export function CommandPalette({ open, onClose }: CommandPaletteProps) {
  const navigate = useNavigate();
  const { audioEnabled, setAudioEnabled } = useApp();
  const [query, setQuery] = useState("");

  useEffect(() => {
    if (!open) setQuery("");
  }, [open]);

  const actions = [
    { id: "nav-home", label: "Overview & Corridor Status", group: "Workspace", icon: LayoutDashboard, run: () => navigate("/") },
    { id: "nav-cmd", label: "Command Centre (Live Video)", group: "Workspace", icon: Radio, run: () => navigate("/command-centre") },
    { id: "nav-col", label: "Trajectory & Collision Kinematics", group: "Workspace", icon: Crosshair, run: () => navigate("/collision-intelligence") },
    { id: "nav-nm", label: "Near-Miss Investigation Ledger", group: "Intelligence", icon: AlertTriangle, run: () => navigate("/near-miss-analytics") },
    { id: "nav-sim", label: "What-If Counterfactual Studio", group: "Intelligence", icon: Sliders, run: () => navigate("/simulator") },
    { id: "nav-map", label: "Corridor GIS & Black Spot Map", group: "Intelligence", icon: MapIcon, run: () => navigate("/safety-map") },
    { id: "nav-auth", label: "Authority Safety Reports", group: "Governance", icon: BarChart3, run: () => navigate("/authority") },
    { id: "nav-set", label: "System Config & Benchmarks", group: "Governance", icon: SettingsIcon, run: () => navigate("/settings") },
    { id: "act-demo", label: "Open Command Centre Demo Feed", group: "Action", icon: Play, run: () => navigate("/command-centre") },
    {
      id: "act-audio",
      label: audioEnabled ? "Mute Warning Audio" : "Enable Warning Audio",
      group: "Action",
      icon: Volume2,
      run: () => setAudioEnabled(!audioEnabled),
    },
  ];

  const filtered = actions.filter((a) => a.label.toLowerCase().includes(query.trim().toLowerCase()));

  return (
    <AnimatePresence>
      {open && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.12 }}
          onClick={onClose}
          className="fixed inset-0 z-50 bg-black/65 backdrop-blur-xs flex items-start justify-center pt-[14vh] px-4"
        >
          <motion.div
            initial={{ opacity: 0, scale: 0.97, y: -6 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.98, y: -4 }}
            transition={{ duration: 0.14, ease: [0.16, 1, 0.3, 1] }}
            onClick={(e) => e.stopPropagation()}
            className="w-full max-w-lg rounded-lg bg-[var(--bg-surface)] border border-[var(--border-hover)] shadow-[0_20px_50px_rgba(0,0,0,0.65)] overflow-hidden"
          >
            <div className="flex items-center gap-2.5 px-3.5 py-2.5 border-b border-[var(--border-subtle)]">
              <Search className="w-4 h-4 text-[var(--text-muted)] shrink-0" />
              <input
                autoFocus
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Jump to module or command..."
                className="flex-1 bg-transparent text-sm text-[var(--text-primary)] placeholder:text-[var(--text-muted)] focus:outline-none"
              />
              <kbd className="kbd-chip">Esc</kbd>
            </div>

            <div className="max-h-80 overflow-y-auto py-1.5 divide-y divide-[var(--border-subtle)]/50">
              {filtered.length === 0 ? (
                <div className="px-4 py-6 text-center text-xs text-[var(--text-muted)]">No matching modules found.</div>
              ) : (
                filtered.map((item) => {
                  const Icon = item.icon;
                  return (
                    <button
                      key={item.id}
                      type="button"
                      onClick={() => {
                        item.run();
                        onClose();
                      }}
                      className="w-full flex items-center justify-between px-3.5 py-2.5 text-left text-xs hover:bg-[var(--accent-primary-soft)] transition-colors"
                    >
                      <span className="flex items-center gap-2.5 text-[var(--text-primary)] font-medium">
                        <Icon className="w-3.5 h-3.5 text-[var(--accent-sky)]" />
                        {item.label}
                      </span>
                      <span className="text-[11px] text-[var(--text-muted)]">{item.group}</span>
                    </button>
                  );
                })
              )}
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
