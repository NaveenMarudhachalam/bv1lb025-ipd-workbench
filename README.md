# ROHM `BV1LB025EFJ-C` — Interactive IPD Workbench

**System-to-Silicon** interactive web workbench, zero-to-hero study guide, behavioral SPICE model, and Python corner analyzer for the **ROHM `BV1LB025EFJ-C`** automotive 1-channel low-side Intelligent Power Device (`HTSOP-J8`, `25 mΩ` typ, `42–54 V` active clamp, `220 mJ` single-pulse energy, AEC-Q100 Grade 1).

## Live Interactive App (No Login Required)

- **Open in any browser or phone:** [https://naveenmarudhachalam.github.io/bv1lb025-ipd-workbench/](https://naveenmarudhachalam.github.io/bv1lb025-ipd-workbench/)

## Quick Links

- **New to IPDs or Analog VLSI?** Read [docs/ipd_basics_from_scratch.md](docs/ipd_basics_from_scratch.md) (plain-English analogies, 5 core physics laws, worked examples, full glossary, and 7 review Q&A cards).
- **Engineering Deep Dive:** Read [docs/bv1lb025_system_report.md](docs/bv1lb025_system_report.md) (verified specs, Foster thermal fit, corner table, cross-page datasheet audit, and 10-minute demo script).
- **Background Reference:** [docs/clamp_energy_vlsi_guide.md](docs/clamp_energy_vlsi_guide.md).

## What's Inside

| Path | Description |
| :--- | :--- |
| `index.html` | Browser-ready **6-tab interactive workbench** (with light/dark theme toggle, works offline too): **Tab 0** Zero-to-Hero Basics & 22-term glossary, **Tab 1** Live Switching & Loss Visualizer, **Tab 2** Clamp-Energy & Fig. 1 `E_AS` SOA Lab, **Tab 3** 6-Step Top-Down Design Flow, **Tab 4** Page 8 Transient Thermal Fit, **Tab 5** 252-Cell Safe-Zone Heatmap & Cross-Page `R_IN` Trap Checker |
| `analysis/bv1lb025_analyzer.py` | Zero-dependency Python 3 corner analyzer (matches `index.html` formulas & Fig. 1 `E_AS` exactly) |
| `analysis/bv1lb025_corners.csv` | Exported 108-row swept corner matrix across `2s2p`, `2s`, and `1s` PCBs |
| `analysis/bv1le080_datasheet_check.py` | Companion check script for public `BV1LE080EFJ-C` comparison |
| `spice/bv1lb025_datasheet_model.sp` | 8-pin behavioral SPICE model (`Active Clamp`, `Caution 3`, `OCP 50 A`, `Dual TSD™`, `I_IN(H2)` fault signaling, 4-stage Foster RC thermal network) |
| `spice/bv1le080_simple.sp` | Simplified companion behavioral SPICE netlist |

## Run Locally / Offline

1. **Web Workbench:** Double-click `index.html` (or serve via `python3 -m http.server 8000`). Works completely standalone in Chrome, Edge, or Safari with built-in light/dark mode.
2. **Python Corner Analyzer:**
   ```bash
   python3 analysis/bv1lb025_analyzer.py
   ```

## Datasheet Source & Notice

All device parameters, protection thresholds, and curves trace directly to the official public **ROHM `BV1LB025EFJ-C`** datasheet (`TSZ02201-0GYG1G400120-1-2`, `20.Nov.2020 Rev.001`). The vendor PDF is **not** redistributed in this repository; please download it directly from ROHM Semiconductor if needed.
