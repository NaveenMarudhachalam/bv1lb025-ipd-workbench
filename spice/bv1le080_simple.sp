* ============================================================================
* ROHM BV1LE080EFJ-C — Minimal Datasheet-Exact Behavioral Model
* ============================================================================
* Compatible with: LTspice & ngspice
* Every device parameter below comes directly from the public BV1LE080EFJ-C
* datasheet / catalog (Rev.001, 08.Feb.2022) — NO invented multi-stage RC!
*
* Note: BV1LE080EFJ-C does NOT include Open Load Detection (OLD); see comment
*       at bottom for the 2-line addition when adapting to your injector chip.
* ============================================================================

* --- Datasheet Parameters: BV1LE080EFJ-C (Public Specs) ---
.param RDS25     = 0.080    ; Typ R_DS(on) at 25C, VIN=5V, IOUT=1.5A [ohm]
.param ALPHA_RDS = 0.0072   ; Derived from max 105m (25C) -> 200m (150C) [1/C]
.param VCL_MIN   = 40.0     ; Active clamp voltage, min [V]
.param ILIM_MIN  = 9.0      ; OCP current limit, min (typ=13A) [A]
.param TSD_OFF   = 175      ; Dual TSD absolute shutdown [C]
.param TSD_ON    = 150      ; Dual TSD auto-restart [C] (25C hysteresis)
.param RTH_JA    = 28.1     ; JESD51 4-layer 2s2p [C/W] (2s=39.8, 1s=131.2)
.param CTH_NOTE  = 10m      ; Placeholder only — fit from datasheet Z_th(t) curve

* --- External ECU / Fuel-Injector Load Parameters ---
.param VBAT      = 13.5     ; Battery rail [V]
.param L_INJ     = 10m      ; Fuel injector inductance [H]
.param R_COIL25  = 12.0     ; Injector coil resistance at 25C [ohm]
.param T_COIL    = 25       ; Coil temperature [C]
.param T_ON      = 3.5m     ; Pulse width [s]
.param T_PER     = 30m      ; Period [s] (4000 RPM, 4-stroke, 1 inj/cyc)
.param TA        = 85       ; Ambient temperature [C]

* --- Circuit Connections ---
V_BAT   VBAT_N 0 DC {VBAT}
V_CTRL  IN     0 PULSE(0 5 0.5m 1u 1u {T_ON} {T_PER})
V_TA    TA_N   0 DC {TA}

* Injector coil (temp-scaled copper resistance)
R_COIL  VBAT_N N_L {max(0.1, R_COIL25 * (1 + 0.00393 * (T_COIL - 25)))}
L_COIL  N_L    OUT {L_INJ}

* Minimal BV1LE080EFJ-C behavioral IPD instance
X_IPD   OUT IN 0 TA_N TJ BV1LE080_SIMPLE
+       RDS25={RDS25} ALPHA_RDS={ALPHA_RDS} VCL={VCL_MIN} ILIM={ILIM_MIN}
+       TSD_OFF={TSD_OFF} TSD_ON={TSD_ON} RTH_JA={RTH_JA} CTH={CTH_NOTE}

* --- Subcircuit: Minimal Datasheet-Exact Low-Side IPD ---
.subckt BV1LE080_SIMPLE D IN S TA TJ
+       RDS25=0.080 ALPHA_RDS=0.0072 VCL=40.0 ILIM=9.0
+       TSD_OFF=175 TSD_ON=150 RTH_JA=28.1 CTH=10m

  * 1) Smooth CMOS gate command (VIN = 3.0..5.5V) gated by absolute TSD
  B_GCMD G_CMD 0 V = 0.5 * (1 + tanh((V(IN, S) - 2.5) / 0.2))
  B_GEFF G_EFF 0 V = V(G_CMD) * (1 - V(TSD_F))

  * 2) R_DS(on)(Tj) linear fit from datasheet 25C -> 150C
  B_RDS  RDS_N 0 V = {RDS25} * (1 + {ALPHA_RDS} * (V(TJ) - 25))

  * 3) Main LDMOS: ON w/ OCP limit + Active Clamp (V_CL) + Body Diode
  B_ICH  D S I = if(V(D,S) >= 0,
  +  V(G_EFF) * {ILIM} * tanh((V(D,S) / max(0.01, V(RDS_N))) / {ILIM})
  +  + (1 - V(G_EFF)) * max(0, (V(D,S) - {VCL}) / 0.15),
  +  V(D,S) / 0.05)

  * 4) Single-pole thermal model using EXACT datasheet Rth_JA (p.5)
  *    Replace CTH once you read a pulse point from the datasheet Z_th(t) plot.
  B_PWR  0  TJ I = max(0, V(D,S) * I(B_ICH))
  R_TH   TJ TA {RTH_JA}
  C_TH   TJ TA {CTH}

  * 5) Absolute TSD auto-restart (175C OFF / 150C ON)
  B_TSDR TSD_R 0 V = 0.5 * (1 + tanh((V(TJ) - {TSD_OFF}
  +                  + ({TSD_OFF} - {TSD_ON}) * V(TSD_F)) / 1.5))
  R_TSD  TSD_R TSD_F 1k
  C_TSD  TSD_F 0     10n
.ends BV1LE080_SIMPLE

* --- Transient Analysis & Automated Measurements ---
.tran 1u 8m 0 2u
.meas tran I_PEAK     MAX I(L_COIL)
.meas tran V_CLAMP    MAX V(OUT)
.meas tran E_CLAMP_J  INTEG (V(OUT)*I(L_COIL)) FROM={0.5m+T_ON} TO=8m
.meas tran T_START    WHEN V(OUT)=20 RISE=1
.meas tran T_END      WHEN I(L_COIL)=0.01 FALL=1 TD={0.5m+T_ON}
.meas tran T_DEMAG_MS PARAM (T_END - T_START)*1000

* ============================================================================
* Calibration Check (Datasheet E_AS = 200 mJ @ I_OUT(START)=1.5A, Tj=25C):
*   Set VBAT=12, L_INJ=120m, R_COIL25=0.5, TA=25, T_ON=15m, .tran 5u 25m
*   -> I_PEAK ≈ 1.5A, E_CLAMP_J ≈ 200mJ (correlate before sweeping corners!)
*
* Optional Additions for Your Fuel-Injector Chip:
*   - Dynamic ΔTj (80C OFF / 45C ON): add a second RC stage for T_die and trip
*     on max(TJ - TSD_OFF, (TJ - T_die) - 80) with hysteresis.
*   - OLD (Open Load Detection): add tiny OFF-state pull-down current + compare
*     V(OUT) < V_OLD when G_CMD=0 after a blanking RC filter.
* ============================================================================
.end
