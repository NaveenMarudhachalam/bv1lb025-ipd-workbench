#!/usr/bin/env python3
"""
ROHM BV1LB025EFJ-C — Datasheet-Exact Clamp-Energy, Loss & Thermal SOA Analyzer.

Zero external dependencies (Python 3 stdlib only).
Every device constant comes directly from bv1lb025efj-c-e.pdf (Rev.001, 20.Nov.2020):
  - R_DS(on): 25.0 mΩ typ (25°C) -> 44.0 mΩ typ (150°C); 32.5 -> 62.5 mΩ max (p. 9)
  - V_OUT(CL): 42 V min / 48 V typ / 54 V max (p. 9, Fig. 8)
  - I_OUT(LIM): 35 A min / 50 A typ / 65 A max (p. 9, Fig. 17)
  - SR_ON / SR_OFF: 0.3 V/µs typ / 0.6 V/µs max (p. 9, Figs. 13–16)
  - E_AS (Fig. 1, p. 4): 220 mJ @ 4A, 25°C; 140 mJ @ 4A, 150°C
  - θ_JA (p. 5): 2s2p = 23.3 °C/W, 2s = 34.0 °C/W, 1s = 121.7 °C/W
  - 4-stage Foster Z_thJA(t) fitted to Page 8 transient curves
"""

from __future__ import annotations

import argparse
import csv
import math
from dataclasses import dataclass
from pathlib import Path

# --- Verified BV1LB025EFJ-C Datasheet Constants ---
R_WIRE = 0.05           # Low-inductance ECU trace/harness resistance [ohm] (editable)
ALPHA_CU = 0.00393      # Copper coil temperature coefficient [1/C]

RDS_CORNERS = {
    "typ": (0.0250, (0.0440 - 0.0250) / (0.0250 * 125.0)),   # 25.0 -> 44.0 mΩ
    "max": (0.0325, (0.0625 - 0.0325) / (0.0325 * 125.0)),   # 32.5 -> 62.5 mΩ
}

VCL_CORNERS = {"min": 42.0, "typ": 48.0, "max": 54.0}
ILIM_TYP = 50.0
ILIM_MIN = 35.0
SR_ON_TYP = 0.3e6       # 0.3 V/µs [V/s]
SR_OFF_TYP = 0.3e6      # 0.3 V/µs [V/s]
TJ_OP_MAX = 150.0       # Recommended operating max Tj [C]
TSD_TYP = 180.0         # Thermal shutdown detected typ [C]
DTJ_TYP = 75.0          # ΔTj protection detected typ [C]

# Steady-state θ_JA (p. 5) & 4-stage Foster RC (R_th [C/W], tau [s]) fitted to p. 8
FOSTER_STAGES = {
    "2s2p": [(0.65, 0.35e-3), (1.85, 12.0e-3), (5.80, 0.50), (15.00, 22.0)],  # sum = 23.3
    "2s":   [(0.65, 0.35e-3), (1.85, 12.0e-3), (8.50, 0.50), (23.00, 28.0)],  # sum = 34.0
    "1s":   [(0.65, 0.35e-3), (1.85, 12.0e-3), (15.50, 0.50), (103.70, 40.0)],  # sum = 121.7
}
THETA_JA = {k: sum(r for r, _ in v) for k, v in FOSTER_STAGES.items()}

# Digitized Figure 1 (p. 4): Active Clamp Energy E_AS [mJ] vs I_OUT(START) [A]
FIG1_25C = [(1.0, 680.0), (2.0, 310.0), (3.0, 250.0), (4.0, 220.0), (5.0, 200.0)]
FIG1_150C = [(1.0, 420.0), (2.0, 200.0), (3.0, 160.0), (4.0, 140.0), (5.0, 130.0)]


def _interp_loglog(pts: list[tuple[float, float]], i_a: float) -> float:
    x = max(1.0, min(5.0, i_a))
    lx = math.log10(x)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 <= x <= x1:
            t = (lx - math.log10(x0)) / (math.log10(x1) - math.log10(x0))
            return 10.0 ** (math.log10(y0) + t * (math.log10(y1) - math.log10(y0)))
    return pts[-1][1]


def eas_limit_mj(i_start_a: float, tj_start_c: float) -> float:
    """Interpolate Figure 1 (p. 4) E_AS [mJ] at (I_OUT(START), Tj(START))."""
    e25 = _interp_loglog(FIG1_25C, i_start_a)
    e150 = _interp_loglog(FIG1_150C, i_start_a)
    frac = max(0.0, min(1.0, (tj_start_c - 25.0) / 125.0))
    return e25 + frac * (e150 - e25)


@dataclass
class CaseInput:
    L_mH: float = 10.0
    R25: float = 12.0
    T_coil: float = 25.0
    V_bat: float = 13.5
    t_on_ms: float = 3.5
    rpm: float = 4000.0
    T_A: float = 85.0
    vcl_corner: str = "min"
    pcb: str = "2s2p"
    rds_corner: str = "typ"
    ilim_a: float = ILIM_TYP


def solve_case(c: CaseInput) -> dict:
    L = c.L_mH * 1e-3
    R_coil = max(0.1, c.R25 * (1.0 + ALPHA_CU * (c.T_coil - 25.0)))
    R_L = R_coil + R_WIRE
    V_cl = VCL_CORNERS[c.vcl_corner]
    rds25, alpha_rds = RDS_CORNERS[c.rds_corner]
    rth_ja = THETA_JA[c.pcb]
    t_on = c.t_on_ms * 1e-3
    f_inj = c.rpm / 120.0  # 4-stroke single injection/cycle
    dV = V_cl - c.V_bat

    if dV <= 0.1:
        return {"invalid": True, "status": "FAIL (NO HEADROOM)"}

    # Self-consistent steady-state Tj loop (8 iterations)
    tj_avg = c.T_A
    I0 = t_demag = E_cl = E_cond = E_sw_on = E_sw_off = P_avg = r_ds = 0.0
    hit_ilim = False

    for _ in range(8):
        r_ds = rds25 * (1.0 + alpha_rds * (tj_avg - 25.0))
        r_tot = R_L + r_ds
        tau_on = L / r_tot
        i_free = (c.V_bat / r_tot) * (1.0 - math.exp(-t_on / tau_on))
        hit_ilim = i_free > c.ilim_a
        I0 = c.ilim_a if hit_ilim else i_free

        # Conduction energy (midpoint integration over 0..t_on)
        n = 200
        dt = t_on / n
        e_c = 0.0
        for k in range(n):
            t = (k + 0.5) * dt
            i_f = (c.V_bat / r_tot) * (1.0 - math.exp(-t / tau_on))
            if i_f <= c.ilim_a:
                e_c += (i_f * i_f * r_ds) * dt
            else:
                e_c += c.ilim_a * max(0.0, c.V_bat - c.ilim_a * R_L) * dt
        E_cond = e_c

        # Inductive turn-ON overlap (nearly ZCS) & turn-OFF slew-rate rise overlap (0 -> V_BAT)
        t_sr_on = c.V_bat / SR_ON_TYP
        E_sw_on = (c.V_bat * c.V_bat * t_sr_on * t_sr_on) / (24.0 * L)

        ratio = (I0 * R_L) / dV
        t_demag = (L / R_L) * math.log(1.0 + ratio)
        E_cl = V_cl * (L / R_L) * (I0 - (dV / R_L) * math.log(1.0 + ratio))

        t_sr_off_rise = min(c.V_bat / SR_OFF_TYP, t_demag)
        E_sw_off = 0.5 * c.V_bat * I0 * t_sr_off_rise

        # Total average silicon loss (switching overlap occurs before flat clamp plateau)
        P_avg = (E_cl + E_cond + E_sw_on + E_sw_off) * f_inj
        tj_avg = c.T_A + P_avg * rth_ja

    E_mag = 0.5 * L * I0 * I0
    E_bat = (c.V_bat / V_cl) * E_cl
    E_R_demag = max(0.0, E_mag + E_bat - E_cl)
    P_peak = V_cl * I0
    bat_factor = (E_cl / E_mag) if E_mag > 1e-12 else 1.0

    # Transient ΔTj during single active-clamp pulse via Page 8 4-stage Foster RC
    stages = FOSTER_STAGES[c.pcb]
    m = 240
    t_end = max(t_demag * 1.15, 0.2e-3)
    dt = t_end / m
    exps = [math.exp(-dt / tau) for _, tau in stages]
    dTs = [0.0] * len(stages)
    max_dT = 0.0
    t_peak_dT = 0.0
    for k in range(m + 1):
        t = k * dt
        if t <= t_demag:
            i_t = max(0.0, (I0 + dV / R_L) * math.exp(-t * R_L / L) - dV / R_L)
            p_t = V_cl * i_t
        else:
            p_t = 0.0
        if k > 0:
            for idx, (r_s, _) in enumerate(stages):
                dTs[idx] = dTs[idx] * exps[idx] + p_t * r_s * (1.0 - exps[idx])
        dT_now = sum(dTs)
        if dT_now > max_dT:
            max_dT = dT_now
            t_peak_dT = t

    tj_peak = tj_avg + max_dT
    eas_lim = eas_limit_mj(I0, tj_avg)
    ecl_mJ = E_cl * 1e3
    pct_eas = (ecl_mJ / eas_lim) * 100.0

    if pct_eas > 100.0 or tj_peak > TSD_TYP:
        status = "FAIL"
    elif pct_eas > 75.0 or tj_peak > TJ_OP_MAX:
        status = "WARN"
    else:
        status = "PASS"

    return {
        "invalid": False,
        "V_cl_V": V_cl,
        "V_bat_V": c.V_bat,
        "R_coil_ohm": R_coil,
        "R_ds_mOhm": r_ds * 1e3,
        "I_0_A": I0,
        "hit_ilim": hit_ilim,
        "t_demag_ms": t_demag * 1e3,
        "E_mag_mJ": E_mag * 1e3,
        "E_bat_mJ": E_bat * 1e3,
        "E_R_demag_mJ": E_R_demag * 1e3,
        "E_cl_mJ": ecl_mJ,
        "E_cond_mJ": E_cond * 1e3,
        "E_sw_on_mJ": E_sw_on * 1e3,
        "E_sw_off_mJ": E_sw_off * 1e3,
        "E_AS_lim_mJ": eas_lim,
        "pct_E_AS": pct_eas,
        "bat_factor": bat_factor,
        "P_peak_W": P_peak,
        "P_avg_W": P_avg,
        "T_j_avg_C": tj_avg,
        "dT_pulse_C": max_dT,
        "t_peak_dT_ms": t_peak_dT * 1e3,
        "T_j_peak_C": tj_peak,
        "status": status,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="BV1LB025EFJ-C Datasheet-Exact Analyzer")
    parser.add_argument("--pcb", choices=["2s2p", "2s", "1s"], default="2s2p")
    parser.add_argument("--rds", choices=["typ", "max"], default="typ")
    args = parser.parse_args()

    print("=" * 129)
    print(f"ROHM BV1LB025EFJ-C CORNER SUMMARY  |  PCB={args.pcb} (θJA={THETA_JA[args.pcb]:.1f} C/W)  "
          f"RDS={args.rds}  V_CL=42/48/54 V  OCP=50 A typ")
    print("Fig. 1 Check: E_AS(4 A, 25°C) =", f"{eas_limit_mj(4.0, 25.0):.1f} mJ  |  "
          "E_AS(4 A, 150°C) =", f"{eas_limit_mj(4.0, 150.0):.1f} mJ  (Datasheet Table p.4: 220 / 140 mJ)")
    print("=" * 129)

    hdr = (f"{'Scenario':<33} {'V_CL':>5} {'I0(A)':>6} {'t_dem':>6} {'E_sw':>6} "
           f"{'E_cnd':>6} {'E_CL':>7} {'E_AS':>7} {'%EAS':>5} {'P_avg':>6} {'Tj_pk':>7} {'Stat':>5}")
    print(hdr)
    print("-" * 129)

    scenarios = [
        ("PFI Nominal (13.5V, 25C)",   dict(L_mH=10, R25=12.0, T_coil=25,  V_bat=13.5, t_on_ms=3.5, rpm=4000, T_A=25)),
        ("High-I Solenoid (14V, 4A)",  dict(L_mH=15, R25=3.2,  T_coil=25,  V_bat=14.0, t_on_ms=8.0, rpm=2500, T_A=85)),
        ("Jump-Start (18V, 85C)",      dict(L_mH=10, R25=12.0, T_coil=85,  V_bat=18.0, t_on_ms=4.5, rpm=3000, T_A=85)),
        ("Triple Worst (18V, -40C)",   dict(L_mH=15, R25=3.2,  T_coil=-40, V_bat=18.0, t_on_ms=6.0, rpm=4000, T_A=85)),
        ("High-RPM Hot (9k, 125C)",    dict(L_mH=10, R25=12.0, T_coil=125, V_bat=14.5, t_on_ms=5.0, rpm=9000, T_A=125)),
    ]

    for label, kw in scenarios:
        for vc in ("min", "typ"):
            c = CaseInput(vcl_corner=vc, pcb=args.pcb, rds_corner=args.rds, **kw)
            r = solve_case(c)
            e_sw = r["E_sw_on_mJ"] + r["E_sw_off_mJ"]
            print(
                f"{label + ' [' + vc + ']':<33} {r['V_cl_V']:5.0f} {r['I_0_A']:6.2f} "
                f"{r['t_demag_ms']:5.2f}m {e_sw:5.2f}m {r['E_cond_mJ']:5.2f}m {r['E_cl_mJ']:6.2f}m "
                f"{r['E_AS_lim_mJ']:6.1f}m {r['pct_E_AS']:4.0f}% {r['P_avg_W']:5.2f}W "
                f"{r['T_j_peak_C']:6.1f}C {r['status']:>5}"
            )
    print("=" * 129)

    # Export swept CSV covering V_BAT x V_CL x PCB
    out_csv = Path(__file__).resolve().parent / "bv1lb025_corners.csv"
    rows = []
    for pcb in ("2s2p", "2s", "1s"):
        for vb in (6.0, 12.0, 13.5, 16.0, 18.0, 22.0):
            for vc in ("min", "typ", "max"):
                for l_mh, r25 in ((10.0, 12.0), (15.0, 3.2)):
                    c = CaseInput(L_mH=l_mh, R25=r25, T_coil=25.0, V_bat=vb,
                                  t_on_ms=5.0, rpm=4000.0, T_A=85.0,
                                  vcl_corner=vc, pcb=pcb, rds_corner=args.rds)
                    r = solve_case(c)
                    if r["invalid"]:
                        continue
                    rows.append({
                        "PCB": pcb, "theta_JA_C_W": THETA_JA[pcb], "L_mH": l_mh, "R25_ohm": r25,
                        "V_bat_V": vb, "V_CL_corner": vc, **{k: (round(v, 3) if isinstance(v, float) else v)
                                                               for k, v in r.items() if k != "invalid"}
                    })
    with out_csv.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"Wrote {len(rows)} datasheet-exact corner rows to: {out_csv}")


if __name__ == "__main__":
    main()
