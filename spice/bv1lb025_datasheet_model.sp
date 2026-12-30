* ============================================================================
* ROHM BV1LB025EFJ-C — Datasheet-Exact Behavioral SPICE Model
* ============================================================================
* Source: bv1lb025efj-c-e.pdf (20.Nov.2020 Rev.001, HTSOP-J8, 1ch Low-Side IPD)
* Compatible with: LTspice & ngspice (Cadence Spectre Verilog-A notes below)
*
* Covers ALL real BV1LB025EFJ-C blocks (and omits OLD, which isn't on this IC):
*   1) Slew-rate controlled gate (SR_ON / SR_OFF = 0.3 V/us typ, p.9)
*   2) R_DS(on)(Tj) = 25 mΩ typ @25C -> 44 mΩ @150C (alpha = 0.00608 /C, p.9)
*   3) Active Clamp V_OUT(CL) = 42 min / 48 typ / 54 max (p.9, Fig.8)
*      *** CAUTION 3 (p.4 / p.19): Dual TSD does NOT operate during clamping!
*   4) OCP current limit I_OUT(LIM) = 50 A typ (35..65 A, p.9, Fig.17)
*   5) Dual TSD auto-restart: T_TSDD/R = 180/160 C, T_DTJD/R = 75/45 C (p.9, Fig.20)
*   6) Abnormal IN current signaling: I_IN(H1) = 85 uA vs I_IN(H2) = 1000 uA max (p.9)
*   7) 4-Stage Foster Z_thJA(t) thermal network fitted to Page 8 (2s2p = 23.3 C/W)
* ============================================================================

* --- BV1LB025EFJ-C Datasheet Parameters ---
.param RDS25     = 0.0250   ; Typ R_DS(on) @25C, VIN=5V, IOUT=2.4A [ohm] (p.9)
.param ALPHA_RDS = 0.00608  ; Typ slope 25m (25C) -> 44m (150C) [1/C] (p.9)
.param VCL       = 42.0     ; V_OUT(CL): 42 min / 48 typ / 54 max [V] (p.9)
.param ILIM      = 50.0     ; I_OUT(LIM): 35 min / 50 typ / 65 max [A] (p.9)
.param TTSDD     = 180      ; Absolute TSD detect [C] (min=150, typ=180) (p.9)
.param TTSDR     = 160      ; Absolute TSD release [C] (min=135, typ=160) (p.9)
.param TDTJD     = 75       ; Dynamic ΔTj detect [C] typ (p.9, Fig.20)
.param TDTJR     = 45       ; Dynamic ΔTj release [C] typ (p.9, Fig.20)
.param IIN_H1    = 85u      ; Normal ON input current [A] typ (p.9)
.param IIN_H2    = 1000u    ; Abnormal (OCP/TSD) input current [A] max (p.9)
.param IOUT_L    = 2.5u     ; Leakage @150C, 18V [A] typ (max=50u) (p.9)

* --- 4-Stage Foster Z_thJA(t) Fitted to Page 8 (2s2p: sum = 23.3 C/W) ---
.param RTH1 = 0.65          ; Fast LDMOS hotspot [C/W]
.param CTH1 = 538u          ; tau1 = 0.35 ms
.param RTH2 = 1.85          ; Die -> EXP-PAD spreading [C/W]
.param CTH2 = 6.49m         ; tau2 = 12 ms
.param RTH3 = 5.80          ; EXP-PAD -> inner planes [C/W]
.param CTH3 = 86.2m         ; tau3 = 0.50 s
.param RTH4 = 15.0          ; PCB -> ambient [C/W]
.param CTH4 = 1.467         ; tau4 = 22 s

* --- External Application / Testbench Parameters ---
.param VBAT      = 13.5     ; Battery rail [V]
.param L_INJ     = 10m      ; Inductive load [H]
.param R_COIL25  = 12.0     ; Load coil resistance @25C [ohm]
.param T_COIL    = 25       ; Coil temperature [C]
.param T_ON      = 3.5m     ; Gate pulse width [s]
.param T_PER     = 30m      ; Switching period [s]
.param TA        = 85       ; Ambient temperature [C]
.param R_IN_RES  = 330      ; Recommended >=330 ohm IN resistor (Note 10, p.20)

* --- Top-Level Sources ---
V_BAT   VBAT_N 0  DC {VBAT}
V_MCU   MCU_IN 0  PULSE(0 5 0.5m 1u 1u {T_ON} {T_PER})
R_INEXT MCU_IN IN {R_IN_RES}
V_TA    TA_N   0  DC {TA}

* --- Load Selection (Keep ONE active) ---
* [Recipe 1 — Default] Figure 19 Inductive Load Active Clamp:
R_COIL  VBAT_N N_L {max(0.1, R_COIL25 * (1 + 0.00393 * (T_COIL - 25)))}
L_COIL  N_L    OUT {L_INJ}
*
* [Recipe 2] Figure 20 Short-Circuit (OCP 50A -> ΔTj 75/45C -> TSD 180/160C):
*   Comment R_COIL/L_COIL above, uncomment R_STB, set T_ON=20m, .tran 5u 30m
* R_STB VBAT_N OUT 0.2
*
* [Recipe 3] Figure 1 E_AS = 220 mJ @ I_OUT(START)=4A, Tj(START)=25C:
*   Set VBAT=12, L_INJ=20m, R_COIL25=0.5, TA=25, T_ON=7.5m, .tran 2u 15m

* --- Device Instance ---
X_IPD OUT IN 0 TA_N TJ T_DIE OCP_F TSD_F BV1LB025_BEHAV
+     RDS25={RDS25} ALPHA_RDS={ALPHA_RDS} VCL={VCL} ILIM={ILIM}
+     TTSDD={TTSDD} TTSDR={TTSDR} TDTJD={TDTJD} TDTJR={TDTJR}
+     IIN_H1={IIN_H1} IIN_H2={IIN_H2} IOUT_L={IOUT_L}
+     RTH1={RTH1} CTH1={CTH1} RTH2={RTH2} CTH2={CTH2}
+     RTH3={RTH3} CTH3={CTH3} RTH4={RTH4} CTH4={CTH4}

* --- Subcircuit: BV1LB025EFJ-C Behavioral Model ---
.subckt BV1LB025_BEHAV D IN S TA TJ T_DIE OCP_F TSD_F
+       RDS25=0.025 ALPHA_RDS=0.00608 VCL=42 ILIM=50
+       TTSDD=180 TTSDR=160 TDTJD=75 TDTJR=45
+       IIN_H1=85u IIN_H2=1000u IOUT_L=2.5u
+       RTH1=0.65 CTH1=538u RTH2=1.85 CTH2=6.49m RTH3=5.8 CTH3=86.2m RTH4=15 CTH4=1.467

  * 1) Gate threshold & slew-rate stage (~50us ON / ~60us OFF, SR≈0.3 V/us)
  R_G    IN    G_INT 10k
  C_G    G_INT S     1.5n
  B_GCMD G_CMD 0 V = 0.5 * (1 + tanh((V(G_INT, S) - 2.5) / 0.25))

  * TSD disables main channel drive while LEAVING Active Clamp operational (Caution 3!)
  B_GEFF G_EFF 0 V = V(G_CMD) * (1 - V(TSD_F))

  * 2) Dynamic R_DS(on)(Tj)
  B_RDS  RDS_N 0 V = {RDS25} * (1 + {ALPHA_RDS} * (V(TJ) - 25))

  * 3) Main LDMOS + OCP 50A limit + Active Clamp V_CL + Leakage + Body diode
  B_ICH  D S I = if(V(D,S) >= 0,
  +  V(G_EFF) * {ILIM} * tanh((V(D,S) / max(0.005, V(RDS_N))) / {ILIM})
  +  + (1 - V(G_EFF)) * max(0, (V(D,S) - {VCL}) / 0.12)
  +  + (1 - V(G_EFF)) * {IOUT_L},
  +  V(D,S) / 0.05)

  * 4) OCP flag & Abnormal IN pin current signaling (I_IN(H1)=85u vs I_IN(H2)=1000u)
  B_OCP  OCP_F 0 V = V(G_EFF) * 0.5 * (1 + tanh((I(B_ICH) - 0.90 * {ILIM}) / 0.5))
  B_IIN  IN    S I = V(G_CMD) * ({IIN_H1} + max(V(OCP_F), V(TSD_F)) * ({IIN_H2} - {IIN_H1}))
  +                + (1 - V(G_CMD)) * (V(IN, S) / 50k)

  * 5) 4-Stage Foster Z_thJA(t) Thermal Network (Page 8 fit)
  *    N1 = Power MOS hotspot (TJ) | N2 = die/EXP-PAD (T_DIE) | N3 = plane | N4 = PCB
  B_PWR  0  N1 I = max(0, V(D,S) * I(B_ICH))
  R_TH1  N1 N2 {RTH1}
  C_TH1  N1 N2 {CTH1}
  R_TH2  N2 N3 {RTH2}
  C_TH2  N2 N3 {CTH2}
  R_TH3  N3 N4 {RTH3}
  C_TH3  N3 N4 {CTH3}
  R_TH4  N4 TA {RTH4}
  C_TH4  N4 TA {CTH4}
  E_TJ   TJ    0 N1 0 1
  E_TDIE T_DIE 0 N2 0 1

  * 6) Dual TSD (Absolute 180/160 C OR Dynamic ΔTj 75/45 C) with Auto-Restart
  *    NOTE: Suppressed when drain is actively clamping (Caution 3, p.4 / p.19)
  B_CLAMP_ON CL_ON 0 V = (1 - V(G_EFF)) * 0.5 * (1 + tanh((V(D,S) - ({VCL} - 2)) / 0.5))
  B_TSDR TSD_R 0 V = (1 - V(CL_ON)) * 0.5 * (1 + tanh((max(
  +  V(TJ) - {TTSDD} + ({TTSDD} - {TTSDR}) * V(TSD_F),
  +  (V(TJ) - V(T_DIE)) - {TDTJD} + ({TDTJD} - {TDTJR}) * V(TSD_F)) / 1.5))
  R_TSD  TSD_R TSD_F 1k
  C_TSD  TSD_F 0     10n
.ends BV1LB025_BEHAV

* --- Transient Analysis & Measurements ---
.tran 1u 8m 0 2u
.meas tran I_PEAK     MAX I(L_COIL)
.meas tran V_CLAMP    MAX V(OUT)
.meas tran P_CLAMP_PK MAX (V(OUT)*I(L_COIL)) WHEN V(IN)<1
.meas tran E_CLAMP_J  INTEG (V(OUT)*I(L_COIL)) FROM={0.5m+T_ON} TO=8m
.meas tran T_START    WHEN V(OUT)=20 RISE=1
.meas tran T_END      WHEN I(L_COIL)=0.01 FALL=1 TD={0.5m+T_ON}
.meas tran T_DEMAG_MS PARAM (T_END - T_START)*1000
.meas tran TJ_PEAK    MAX V(TJ)
.meas tran DTJ_PEAK   MAX (V(TJ) - V(T_DIE))
.meas tran OCP_TRIP   MAX V(OCP_F)
.meas tran TSD_TRIP   MAX V(TSD_F)

* Spectre Verilog-A note: Convert B_ICH/B_PWR/B_IIN/B_TSDR into a concise
* `module bv1lb025_behav` using `I(d,s) <+ ...` and `ddt()` for the 4 Foster stages.
.end
