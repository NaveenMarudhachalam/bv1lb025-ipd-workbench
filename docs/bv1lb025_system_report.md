# ROHM `BV1LB025EFJ-C` — System-to-Silicon IPD Engineering Report

> [!NOTE]
> Prepared from the official public datasheet `bv1lb025efj-c-e.pdf` (`TSZ02201-0GYG1G400120-1-2`, `20.Nov.2020 Rev.001`). Every device constant, protection threshold, and thermal curve in the interactive workbench, Python analyzer, and SPICE model traces directly to this document.

> [!TIP]
> **New to IPDs or Analog VLSI?** Start with the plain-English companion guide [ipd_basics_from_scratch.md](./ipd_basics_from_scratch.md) — it explains every term, analogy, worked formula, and review Q&A from zero background.

---

## 1. Executive Summary

This project delivers a **System-to-Silicon analysis toolkit** for the **ROHM `BV1LB025EFJ-C`** automotive 1-channel low-side Intelligent Power Device (`HTSOP-J8`, `25 mΩ` typ, `42–54 V` active clamp, `220 mJ` single-pulse energy, AEC-Q100 Grade 1).

Rather than repeating the datasheet block diagram, this work connects **real automotive/ECU stress conditions** directly to **internal BCD analog design trade-offs** via:
1. An **interactive 6-tab web workbench** ([bv1lb025_ipd_workbench.html](https://naveenmarudhachalam.github.io/bv1lb025-ipd-workbench/)) with a **Tab 0 Zero-to-Hero Basics & 22-term glossary**, live animated switching/loss visualization, digitized Figure 1 `E_AS` SOA plots, an interactive 6-step top-down design flow calculator, a Page 8 thermal curve fit, and a **2D Safe-Zone Map + Cross-Page Datasheet Audit**.
2. A **datasheet-exact behavioral SPICE testbench** ([bv1lb025_datasheet_model.sp](../spice/bv1lb025_datasheet_model.sp)) modeling **Active Clamp**, **Caution 3**, **OCP `50 A`**, **Dual TSD™**, **`I_IN(H2)` fault signaling**, and a **4-stage Foster RC thermal network**.
3. A **zero-dependency Python corner analyzer** ([bv1lb025_analyzer.py](../analysis/bv1lb025_analyzer.py)) exporting 108 swept corner rows to [bv1lb025_corners.csv](../analysis/bv1lb025_corners.csv).

---

## 2. Verified Datasheet Specification Summary (`bv1lb025efj-c-e.pdf`)

| Parameter | Symbol | Min / Typ / Max | Test Condition | Citation |
| :--- | :--- | :--- | :--- | :--- |
| Package & Pinout | `HTSOP-J8` | `4.9 × 6.0 × 1.0 mm` | Pin 1 `IN`, Pins 5–8 `GND`, **`EXP-PAD = OUT`** | p. 1, 3, 22 |
| Input Supply Range | `V_IN` | `3.5 / 5.0 / 5.5 V` | Recommended operating (`T_j = −40 to +150 °C`) | p. 5 |
| On-State Resistance (25 °C) | `R_DS(on)` | `— / 25.0 / 32.5 mΩ` | `V_IN = 5 V, I_OUT = 2.4 A, T_j = 25 °C` | p. 9, Fig. 6 |
| On-State Resistance (150 °C) | `R_DS(on)` | `— / 44.0 / 62.5 mΩ` | `α_typ = 0.00608 /°C`, `α_max = 0.00738 /°C` | p. 9, Fig. 6 |
| Output Clamp Voltage | `V_OUT(CL)` | `42 / 48 / 54 V` | `V_IN = 0 V, I_OUT = 1 mA` (flat vs. `T_j`) | p. 9, Fig. 8 |
| Single-Pulse Clamp Energy | `E_AS` | `220 mJ` (`25 °C`) / `140 mJ` (`150 °C`) | `I_OUT(START) = 4 A` (`150 °C` not 100% tested) | p. 4, Fig. 1 |
| Overcurrent Limit (`OCP`) | `I_OUT(LIM)` | `35 / 50 / 65 A` | `V_IN = 5 V, T_j = 25 °C` (abs max `35 A` limited) | p. 4, 9, Fig. 17 |
| Absolute `TSD` Detect / Release | `T_TSDD` / `T_TSDR` | `180 °C` / `160 °C` typ | `150 °C` / `135 °C` min; `20 °C` typ hysteresis | p. 9, Fig. 20 |
| Dynamic `ΔTj` Detect / Release | `T_DTJD` / `T_DTJR` | `75 °C` / `45 °C` typ | `T_POWER-MOS − T_AMB`; `30 °C` typ hysteresis | p. 9, Fig. 20 |
| Turn-ON / Turn-OFF Time | `t_ON` / `t_OFF` | `50 (100)` / `60 (120) µs` | `R_L = 4.7 Ω, V_BAT = 12 V, T_j = 25 °C` | p. 9, Fig. 18 |
| Slew Rate ON / OFF | `SR_ON` / `SR_OFF` | `— / 0.3 / 0.6 V/µs` | `R_L = 4.7 Ω, V_BAT = 12 V, T_j = 25 °C` | p. 9, Figs. 13–16 |
| Input Current (Normal / Fault) | `I_IN(H1)` / `I_IN(H2)` | `85 (170) µA` / `≤ 1000 µA` | `I_IN(H2)` asserted when `TSD` or `OCP` is active | p. 9 |
| Output Leakage Current | `I_OUT(L)` | `2.5 / 50.0 µA` max | `V_IN = 0 V, V_OUT = 18 V, T_j = 150 °C` | p. 9, Fig. 7 |
| Thermal Resistance | `θ_JA` | `121.7 / 34.0 / 23.3 °C/W` | JESD51: `1s` / `2s` / `2s2p` (still air) | p. 5–7 |
| Open Load Detection (`OLD`) | — | **Not implemented** | Present on dedicated multi-ch injector driver ICs | p. 1, 3 |

---

## 3. Top-Down Analog VLSI IPD Design Flow

```mermaid
flowchart TD
    S1["1. Package Power Budget: P_max = (T_j,max - T_A,max) / θ_JA"] --> S2["2. Power Law (P = I²R): Target R_DS(on)(150°C) -> ÷1.76 for 25°C"]
    S2 --> S3["3. Voltage Class & Area: BV_DSS > 54 V (V_CL,max), A = R_on,sp / R_DS(25°C)"]
    S3 --> S4["4. Clamp-Energy Loop-Back: Check P_CL,avg & E_CL vs Fig. 1 E_AS"]
    S4 -- "Clamp-SOA Limited: grow area!" --> S3
    S4 --> S5["5. Protection & Diagnostics: OCP (35-65 A), Dual TSD (180°/Δ75°), OLD (>50 µA)"]
    S5 --> S6["6. Gate Drive & Layout: SR=0.3 V/µs, EXP-PAD vias, Star GND, 330 Ω IN res"]
```

- **Key insight:** Moving from `1s` (`121.7 °C/W`) to `2s2p` (`23.3 °C/W`) multiplies allowable power budget $P_{\max}$ by **`5.2×`** in the same `HTSOP-J8` footprint.
- **Hot-to-cold scaling:** Because `R_DS(on)` typ rises **`1.76×`** from `25 °C → 150 °C` (`25 mΩ → 44 mΩ`; **`1.92×`** at max corner), conduction sizing must divide the `150 °C` resistance limit down before setting `R_on,sp` die area.
- **Loop-back:** Repetitive active clamping injects $P_{\text{CL,avg}} = E_{\text{CL}} \cdot f_{\text{inj}}$ directly out of $P_{\max}$, and high-current inductive turn-off forces the LDMOS area to be **clamp-SOA limited** rather than `R_DS(on)` limited.

---

## 4. Loss Physics & Page 8 Transient Thermal Model

### Exact Energy & Loss Equations
1. **Copper coil resistance shift:** $R_{\text{coil}}(T) = R_{25}\,[1 + 0.00393\,(T - 25)]$
2. **Active clamp demagnetization & silicon energy (with headroom $V_{\text{CL}} - V_{\text{BAT}}$):**
   $$t_{\text{demag}} = \frac{L}{R_L}\ln\!\left(1 + \frac{I_0 R_L}{V_{\text{CL}} - V_{\text{BAT}}}\right), \qquad E_{\text{CL}} = V_{\text{CL}}\frac{L}{R_L}\left[I_0 - \frac{V_{\text{CL}} - V_{\text{BAT}}}{R_L}\ln\!\left(1 + \frac{I_0 R_L}{V_{\text{CL}} - V_{\text{BAT}}}\right)\right]$$
3. **Energy conservation:** $E_{\text{mag}} + E_{\text{bat}} = E_{\text{CL}} + E_{R,\text{demag}}$ (battery keeps feeding energy during braking!).
4. **Switching overlap loss (`SR_ON / SR_OFF = 0.3 V/µs`):**
   - Inductive turn-on is nearly zero-current switching: $E_{\text{sw,on}} = \frac{V_{\text{BAT}}^2 \, t_{\text{sr,on}}^2}{24 L}$
   - Turn-off voltage rise ($0 \to V_{\text{BAT}}$): $E_{\text{sw,off}} = \frac{1}{2} V_{\text{BAT}} I_0 \min(V_{\text{BAT}} / SR_{\text{OFF}}, t_{\text{demag}})$

### 4-Stage Foster RC Thermal Fit (Calibrated to Page 8 `Z_θJA(t)`)

| Stage | Physical Layer | `2s2p` (`23.3 °C/W`) | `2s` (`34.0 °C/W`) | `1s` (`121.7 °C/W`) |
| :--- | :--- | :--- | :--- | :--- |
| 1 (`τ₁ = 0.35 ms`) | Fast LDMOS silicon hotspot | `0.65 °C/W` | `0.65 °C/W` | `0.65 °C/W` |
| 2 (`τ₂ = 12 ms`) | Die → `EXP-PAD` spreading | `1.85 °C/W` | `1.85 °C/W` | `1.85 °C/W` |
| 3 (`τ₃ = 0.50 s`) | `EXP-PAD` → copper planes | `5.80 °C/W` | `8.50 °C/W` | `15.50 °C/W` |
| 4 (steady state) | PCB → ambient air | `15.00 °C/W` (`22 s`) | `23.00 °C/W` (`28 s`) | `103.70 °C/W` (`40 s`) |

---

## 5. Verified Corner Analysis Results (`bv1lb025_analyzer.py`)

Digitized Figure 1 check: **`E_AS(4 A, 25 °C) = 220.0 mJ`** and **`E_AS(4 A, 150 °C) = 140.0 mJ`** (exact datasheet table match on p. 4).

### 4-Layer `2s2p` (`θ_JA = 23.3 °C/W`), `R_DS(on)` typ (`25 → 44 mΩ`), `V_CL = 42 V (min)`

| Scenario | `I₀` (A) | `t_demag` | `E_sw` | `E_cond` | `E_CL` | Fig. 1 `E_AS` | `% E_AS` | `P_avg` | `T_j,peak` | Status |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| PFI Nominal (`10 mH, 12 Ω, 13.5 V, 25 °C`) | `1.10` | `0.32 ms` | `0.34 mJ` | `0.07 mJ` | `6.87 mJ` | `598.9 mJ` | **`1%`** | `0.24 W` | `39.8 °C` | **PASS** |
| Jump-Start (`10 mH, 12 Ω, 18 V, 85 °C`) | `1.21` | `0.38 ms` | `0.66 mJ` | `0.18 mJ` | `8.62 mJ` | `442.1 mJ` | **`2%`** | `0.24 W` | `101.3 °C` | **PASS** |
| High-RPM Hot (`10 mH, 12 Ω, 9k, 125 °C`) | `0.86` | `0.25 ms` | `0.30 mJ` | `0.13 mJ` | `4.24 mJ` | `455.0 mJ` | **`1%`** | `0.35 W` | `139.2 °C` | **PASS** |
| High-I Solenoid (`15 mH, 3.2 Ω, 14 V, 85 °C`) | `3.52` | `1.58 ms` | `1.15 mJ` | `2.05 mJ` | **`110.08 mJ`** | `155.4 mJ` | **`71%`** | `2.36 W` | **`208.6 °C`** | **FAIL** |
| Triple Worst (`15 mH, 3.2 Ω, 18 V, −40 °C`) | `4.56` | `2.34 ms` | `2.46 mJ` | `3.12 mJ` | **`209.95 mJ`** | `134.1 mJ` | **`157%`** | `7.18 W` | **`354.1 °C`** | **FAIL** |

- **Takeaway 1 (Dominant loss):** In the `High-I Solenoid` case, active clamping (`110.1 mJ`) is **`97.2%`** of total per-cycle silicon loss (`E_cond = 1.8%`, `E_sw = 1.0%`)!
- **Takeaway 2 (PCB sensitivity):** On a `1s` PCB (`121.7 °C/W`) with max `R_DS(on)`, even `High-RPM Hot (9k, 125 °C)` jumps from `139.2 °C` to **`174.4 °C` (WARN)**—above the `150 °C` operating limit.

---

## 6. Four High-Impact Silicon Findings Straight From the Datasheet

> [!WARNING]
> **1. Dual TSD™ is Disabled During Active Clamping (Caution 3, p. 4 & p. 19):**
> During inductive turn-off clamping, thermal shutdown does **not** operate. Single-pulse protection depends strictly on LDMOS clamp SOA and staying inside Figure 1 `E_AS`. Under repetitive high-current pulsing, `T_j` rises and derates `E_AS` from `220 mJ → 140 mJ` (`−36%`) at `4 A`!

> [!CAUTION]
> **2. Parasitic BJT Negative-Current Path (Note 10, Figs. 21–22, p. 20):**
> If `OUT` dips below **`−0.3 V`** (ground shift or inductive undershoot), a parasitic transistor (`N+sub / N-epi / P− / N+`) pulls current straight out of the MCU `IN` pin. Adding **`≥ 330 Ω`** in series with `IN` protects the MCU—and should be factored into `V_IN(TH)` drop at `I_IN(H2) = 1 mA` (`1 mA × 330 Ω = 0.33 V`).

3. **Pin-Saving Fault Signaling via `I_IN(H2)` (p. 9):** Because `HTSOP-J8` omits a dedicated `ST` diagnostic pin, normal ON input current is `I_IN(H1) = 85 µA` typ while **`OCP` or `TSD` raises it up to `1000 µA max`**. Any fuel-injector variant that adds **`OLD`** must size its OFF-state pull-down current comfortably above `I_OUT(L) = 50 µA max @ 150 °C`.
4. **`EXP-PAD = OUT` & Star Grounding (p. 3, 6–7, Note 2):** The exposed pad is connected to the **switching drain (`0 → 54 V`)**, not ground, requiring isolated thermal planes + vias (`1.2 mm` pitch / `0.3 mm` Ø) and careful separation of `GND 5–8` power return from small-signal ground.

---

## 6B. Constructive Cross-Page Datasheet Audit & 2D Safe-Zone Map (Tab 5)

To go beyond standard datasheet summary work, **Tab 5** of the interactive workbench adds two customer-facing design-in assets rarely built during an internship:

1. **2D Customer Safe-Zone Map (`L` vs. `I₀` Go / No-Go Heatmap):** Sweeps `18 × 14 = 252` automotive load combinations (`I₀ = 0.5 → 5.0 A`, `L = 2 → 30 mH`) live against both **Figure 1 `E_AS`** (single-pulse clamp limit) and **`T_j,peak ≤ 150 °C`** (repetitive thermal limit) for any chosen `V_BAT`, `RPM`, `T_A`, PCB stack (`1s` / `2s` / `2s2p`), and `V_OUT(CL)` corner. Hovering or clicking any cell shows exact `E_CL`, `E_AS`, `t_demag`, `T_j,peak`, and an actionable FAE recommendation (*Safe / Upgrade PCB / External Clamp*).

2. **Four Constructive Cross-Page Datasheet Watchouts:**

| # | Cross-Page Pair | Design-In Watchout | Constructive Recommendation |
| :-: | :--- | :--- | :--- |
| 1 | **p. 9 `I_IN(H2)` × p. 20 Note 10** | Note 10 recommends `R_IN ≥ 330 Ω` for negative-`OUT` protection. During `OCP`/`TSD`, `I_IN(H2)` jumps to **`1000 µA max`**, dropping **`0.33 V`** (`1.0 V` @ `1 kΩ`). On a **`3.3 V` MCU**, `V_IN` falls to **`2.97 V < 3.5 V`** (`V_IN(TH) max`). | Drive from `5 V` logic (`4.67 V ≥ 3.5 V`), or add a Schottky clamp / note minimum `V_OH` margin next to Note 10. Interactive checker included in Tab 5. |
| 2 | **p. 4 Abs Max vs. p. 9 `V_OUT(CL)`** | Page 4 lists Abs Max `V_OUT = +42 V`, while Page 9 specifies active clamp `V_OUT(CL) = 42–54 V`. | Add a 1-line footnote clarifying `+42 V` applies to static DC whereas `42–54 V` is permitted during self-clamping to prevent customer FAQs. |
| 3 | **p. 4 Fig. 1 `E_AS` vs. `E_AR`** | Figure 1 rates **single-pulse `E_AS`** (`150 °C` marked *\*2 Not 100% tested*), whereas fuel injectors clamp **billions of times** over vehicle lifetime. | Verify repetitive-pulse `E_AR` derating on the internal qualification report before signing off high-`L` / high-`I₀` injector loads. |
| 4 | **p. 9 Fig. 7 `I_OUT(L)` Floor for `OLD`** | Off-state leakage reaches **`50 µA max @ 150 °C, 18 V`**. | On fuel-injector derivatives implementing **Open Load Detection (`OLD`)**, size pull-down current comfortably above `50 µA` (+ harness moisture margin) to avoid false OBD faults. |

---

## 7. Complete Project Deliverables & 10-Minute Demo Script

### Deliverables
- **Zero-to-Hero Plain-English Guide:** [ipd_basics_from_scratch.md](./ipd_basics_from_scratch.md)
- **Interactive 6-Tab Web App (Tab 0 Basics + Tabs 1–5 Labs):** [bv1lb025_ipd_workbench.html](https://naveenmarudhachalam.github.io/bv1lb025-ipd-workbench/)
- **Datasheet-Exact SPICE Model:** [bv1lb025_datasheet_model.sp](../spice/bv1lb025_datasheet_model.sp)
- **Portable Python Analyzer & CSV:** [bv1lb025_analyzer.py](../analysis/bv1lb025_analyzer.py) & [bv1lb025_corners.csv](../analysis/bv1lb025_corners.csv)
- **Clamp Energy Background Guide:** [clamp_energy_vlsi_guide.md](./clamp_energy_vlsi_guide.md)

### 10-Minute Review Demo Flow
1. **0–2 min (Top-Down Flow — Tab 3):** Walk through the 6-step architecture from `P_max` → `P = I²R` → `R_on,sp` area → the **Clamp-Energy Loop-Back** and toggle `RPM` to watch the live `P_cond + P_clamp` power budget flip from `R_DS(on)`-limited to `Clamp-SOA`-limited.
2. **2–4 min (Live Visualizer — Tab 1):** Play **Mode 1 (Normal PFI)**, **Mode 2 (High-I Clamp — toggle `V_CL` `42 → 54 V`!)**, **Mode 3 (Fig. 20 Short-Circuit: OCP `50 A` → `ΔTj 75/45 °C` → `TSD 180/160 °C` + `I_IN = 1000 µA`)**, and **Mode 4 (Fig. 21/22 Negative OUT — compare `R_IN = 0 / 330 Ω / 1 kΩ`)**.
3. **4–6 min (SOA & Thermal — Tab 2 & Tab 4):** Use the live thermal thermometer bar, **Fig. 1 `E_AS` chart with interpolated `Current T_j` curve**, highlighted `V_OUT(CL)` headroom plot, and **Page 8 Foster fit**.
4. **6–8 min (FAE Safe-Zone Map & Audit — Tab 5):** Sweep `1s → 2s2p` on the **`252`-cell `L × I₀` heatmap**, click a cell to show instant design-in guidance, and demo the **`p. 9 × p. 20` `R_IN` Trap Checker** (`3.3 V + 330 Ω → 2.97 V` risk vs. `5.0 V + 330 Ω → 4.67 V` pass).
5. **8–10 min (Questions & Next Step):** Ask whether the next-gen fuel-injector variant is clamp-SOA limited vs. `R_DS(on)` limited, highlight the 4 constructive datasheet watchouts, and propose calibrating `bv1lb025_datasheet_model.sp` directly against internal Spectre runs.
