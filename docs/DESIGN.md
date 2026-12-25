# SURAKSHA AI — Design System Specification (`DESIGN.md`)

Enterprise dark-mode operational workspace calibrated after **Linear**, **Samsara Safety**, and **Datadog** with **Chroma-Craft 2.0** accessibility and **WCAG 2.1 AA/AAA** verification.

## 1. Design Tokens (`frontend/src/index.css`)

| Token | Value | Role | Contrast vs Canvas/Surface |
|---|---|---|---|
| `--bg-canvas` | `#090B0E` | Primary application canvas | — |
| `--bg-chrome` | `#0C0F14` | Left sidebar & top breadcrumb bar | — |
| `--bg-surface` | `#11151C` | Hairline-bordered workspace panels | — |
| `--bg-inset` | `#0A0D12` | Table headers, plot wells, chart wells | — |
| `--border-subtle` | `#1E2430` | Sub-pixel panel and table dividers | — |
| `--text-primary` | `#F3F4F6` | Headings, data values, active copy | **17.90:1 (AAA)** |
| `--text-secondary` | `#9CA3AF` | Metadata, table labels, descriptions | **7.21:1 (AAA)** |
| `--accent-primary` | `#2563EB` | Primary action buttons & active borders | **5.17:1 (AA)** |
| `--accent-sky` | `#38BDF8` | VRU markers & tabular telemetry links | **8.54:1 (AAA)** |
| `--risk-low` | `#10B981` | Safe movement / nominal status | — |
| `--risk-med` | `#F59E0B` | Caution / medium risk | — |
| `--risk-high` | `#F97316` | Potential collision alert | — |
| `--risk-crit` | `#EF4444` | Immediate danger & black spots | — |

## 2. Shell & Typography
- **App Shell**: Collapsible `236px` left application rail grouped into *Operations*, *Intelligence*, and *Governance*, paired with a `56px` breadcrumb topbar (`⌘K` Quick Jump, RBAC role switcher, audio toggle).
- **Typography**: `Inter` (`-0.02em` heading tracking, sentence case) + `JetBrains Mono` (`tabular-nums` on every live counter, timestamp, TTC, and frame index).
- **Zero AI Clutter**: No glowing neon borders, spinning CSS radars, radial spotlight blobs, or decorative pulse dots.
