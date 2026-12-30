#!/usr/bin/env python3
"""
Minimal Datasheet-Exact Clamp-Energy Check for ROHM BV1LE080EFJ-C.

Zero invented transient RC parameters: uses ONLY published BV1LE080EFJ-C
datasheet / catalog values (Rev.001, 08.Feb.2022) and exact RL equations.
"""

from __future__ import annotations

import math

# --- Published BV1LE080EFJ-C Specs (Public Datasheet / Catalog) ---
RDS25 = 0.080       # Typ R_DS(on) at Tj=25C, VIN=5V, IOUT=1.5A [ohm]
RDS25_MAX = 0.105   # Max R_DS(on) at Tj=25C [ohm]
RDS150_MAX = 0.200  # Max R_DS(on) at Tj=150C [ohm]
ALPHA_RDS = (RDS150_MAX - RDS25_MAX) / (RDS25_MAX * 125.0)  # ~0.00724 / C
VCL_MIN = 40.0      # Output active clamp voltage, min [V]
ILIM_MIN = 9.0      # OCP current limit, min (typ=13.0 A) [A]
EAS_25C_MJ = 200.0  # Single-pulse active clamp energy @ I_OUT(START)=1.5A, Tj=25C [mJ]
TSD_OFF_C = 175.0   # Dual TSD absolute shutdown [C]
RTH_JA = {"2s2p": 28.1, "2s": 39.8, "1s": 131.2}  # JESD51 [C/W] (Datasheet p.5)

ALPHA_CU = 0.00393  # Copper coil tempco [1/C]


def solve_corner(L_mH: float, R25: float, T_coil: float, V_bat: float,
                 t_on_ms: float, rpm: float, T_A: float) -> dict:
    L = L_mH * 1e-3
    R_coil = max(0.1, R25 * (1.0 + ALPHA_CU * (T_coil - 25.0)))
    t_on = t_on_ms * 1e-3
    f_inj = rpm / 120.0  # 4-stroke, 1 injection per cycle
    dV = VCL_MIN - V_bat

    # Steady-state Tj self-consistent loop on 4-layer 2s2p PCB (zero invented C_th!)
    def steady_tj(rth: float) -> tuple[float, float, float, float, float, float, float]:
        tj = T_A
        I0 = t_dem = E_cl = E_cond = P_avg = 0.0
        for _ in range(8):
            r_ds = RDS25 * (1.0 + ALPHA_RDS * (tj - 25.0))
            r_tot = R_coil + r_ds
            tau_on = L / r_tot
            I_free = (V_bat / r_tot) * (1.0 - math.exp(-t_on / tau_on))
            I0 = min(ILIM_MIN, I_free)

            # Midpoint integration of conduction energy over 0..t_on
            n = 200
            dt = t_on / n
            e_c = 0.0
            for k in range(n):
                t = (k + 0.5) * dt
                i_t = min(ILIM_MIN, (V_bat / r_tot) * (1.0 - math.exp(-t / tau_on)))
                e_c += (i_t * i_t * r_ds) * dt
            E_cond = e_c

            ratio = (I0 * R_coil) / dV
            t_dem = (L / R_coil) * math.log(1.0 + ratio)
            E_cl = VCL_MIN * (L / R_coil) * (I0 - (dV / R_coil) * math.log(1.0 + ratio))
            P_avg = (E_cl + E_cond) * f_inj
            tj = T_A + P_avg * rth
        return tj, I0, t_dem, E_cl, E_cond, P_avg, r_ds

    tj_2s2p, I0, t_dem, E_cl, E_cond, P_avg_2s2p, _ = steady_tj(RTH_JA["2s2p"])
    tj_1s, _, _, _, _, _, _ = steady_tj(RTH_JA["1s"])

    E_mag = 0.5 * L * I0 * I0
    E_bat = (V_bat / VCL_MIN) * E_cl

    return {
        "I0": I0,
        "t_dem_ms": t_dem * 1e3,
        "E_mag_mJ": E_mag * 1e3,
        "E_bat_mJ": E_bat * 1e3,
        "E_cl_mJ": E_cl * 1e3,
        "pct_eas": (E_cl * 1e3 / EAS_25C_MJ) * 100.0,
        "P_avg_W": P_avg_2s2p,
        "Tj_2s2p": tj_2s2p,
        "Tj_1s": tj_1s,
    }


def main() -> None:
    print(f"BV1LE080EFJ-C Derived R_DS(on) alpha = {ALPHA_RDS:.5f} /C "
          f"(from 105m max @25C -> 200m max @150C)")
    print()

    # Part A: Datasheet E_AS = 200 mJ Calibration Check at I_OUT(START) = 1.5 A
    print("=== PART A: Datasheet E_AS Calibration (E_AS = 200 mJ @ I0 = 1.5 A, V_CL = 40 V) ===")
    I_test = 1.5
    E_mag_lossless = EAS_25C_MJ * 1e-3  # reference
    for vb in (12.0, 18.0):
        dV = VCL_MIN - vb
        # Lossless: E_CL = 0.5 * L * I0^2 * V_CL / (V_CL - V_BAT)  => solve for L_max
        L_max_mH = (2.0 * E_mag_lossless / (I_test * I_test)) * (dV / VCL_MIN) * 1e3
        # Exact resistive with typical 12 ohm coil (slightly higher L_max since coil helps burn energy)
        R_c = 12.0
        ratio = (I_test * R_c) / dV
        e_per_H = VCL_MIN * (1.0 / R_c) * (I_test - (dV / R_c) * math.log(1.0 + ratio))
        L_max_12ohm_mH = (EAS_25C_MJ * 1e-3 / e_per_H) * 1e3
        print(f"  V_BAT={vb:4.1f}V -> L_max (lossless) = {L_max_mH:6.1f} mH  |  "
              f"L_max (with R=12 ohm) = {L_max_12ohm_mH:6.1f} mH")
    print()

    # Part B: Fuel-Injector Corner Table (Zero Invented Params!)
    print("=== PART B: Fuel-Injector Stress Corners (L=10 mH, R25=12 ohm, V_CL,min=40 V) ===")
    hdr = (f"{'Corner':<26} {'I0(A)':>6} {'t_dem':>7} {'E_mag':>7} {'E_bat':>7} "
           f"{'E_CL':>7} {'%EAS':>6} {'P_avg':>6} {'Tj(2s2p)':>9} {'Tj(1s)':>8}")
    print(hdr)
    print("-" * len(hdr))

    corners = [
        ("Nominal (13.5V, 25C)",    dict(L_mH=10, R25=12, T_coil=25,  V_bat=13.5, t_on_ms=3.5, rpm=4000, T_A=25)),
        ("Jump-Start (18V, 85C)",   dict(L_mH=10, R25=12, T_coil=85,  V_bat=18.0, t_on_ms=4.5, rpm=3000, T_A=85)),
        ("Cold Coil (-40C, 14.5V)", dict(L_mH=10, R25=12, T_coil=-40, V_bat=14.5, t_on_ms=5.0, rpm=2000, T_A=-40)),
        ("Triple Worst (18V,-40C)", dict(L_mH=10, R25=12, T_coil=-40, V_bat=18.0, t_on_ms=6.0, rpm=4000, T_A=85)),
        ("High-RPM Hot (9k, 125C)", dict(L_mH=10, R25=12, T_coil=125, V_bat=14.5, t_on_ms=5.0, rpm=9000, T_A=125)),
    ]
    for name, kw in corners:
        r = solve_corner(**kw)
        print(f"{name:<26} {r['I0']:6.2f} {r['t_dem_ms']:6.2f}m {r['E_mag_mJ']:6.2f}m "
              f"{r['E_bat_mJ']:6.2f}m {r['E_cl_mJ']:6.2f}m {r['pct_eas']:5.1f}% "
              f"{r['P_avg_W']:5.2f}W {r['Tj_2s2p']:8.1f}C {r['Tj_1s']:7.1f}C")

    print("\nNOTE: Compare Tj directly to TSD_OFF = 175C and Tj_max (recommended) = 150C.")


if __name__ == "__main__":
    main()
