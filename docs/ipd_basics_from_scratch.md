# Fuel-Injector IPD Explained From Zero Background (`BV1LB025EFJ-C`)

> [!TIP]
> **New to cars, power electronics, or chip design?** Start right here. This guide explains **every term, formula, and engineering reason** from scratch — no prior Analog VLSI or automotive background required. For interactive sliders and live animations, open **Tab 0 (`0. Start Here (Basics)`)** inside [bv1lb025_ipd_workbench.html](https://naveenmarudhachalam.github.io/bv1lb025-ipd-workbench/).

> [!NOTE]
> All real chip numbers below trace directly to the official public **ROHM `BV1LB025EFJ-C`** datasheet (`bv1lb025efj-c-e.pdf`, `TSZ02201-0GYG1G400120-1-2`, `20.Nov.2020 Rev.001`).

---

## 1. The 2-Minute Story (Zero Jargon)

Imagine trying to turn a heavy garden water valve on and off **50 times every second** using just your pinky finger. You can't do it directly — your finger is too weak!

A car engine has the exact same problem:
- **The fuel injector** is a tiny electromagnetic valve (**solenoid coil**). Give it `12 V` and `1–4 A` of current, and its electromagnet pulls a needle open to spray fuel. Cut the current, and a spring snaps it shut.
- **The car computer (`MCU`)** is smart, like your pinky finger: its output pin only puts out `3.3 V` or `5 V` and a few milliamps (`mA`). It cannot directly power the injector coil.
- **The IPD (Intelligent Power Device)** — here, ROHM's **`BV1LB025EFJ-C`** — is the tough helper switch in between. It combines:
  1. A heavy-duty silicon switch (**`LDMOS`** transistor), plus
  2. Built-in **bodyguards** that protect the switch and car wiring when things go wrong (`Active Clamp`, `OCP`, `Dual TSD™`).

### Why "Low-Side"?
There are two places you can put a switch in a circuit:
- **High-Side:** Between the `+12 V` battery and the fuel injector.
- **Low-Side:** Between the fuel injector and Ground (`0 V`).

`BV1LB025EFJ-C` is a **Low-Side** switch. Putting the switch at Ground makes it simpler and cheaper to turn ON using a normal `3.5–5 V` MCU signal (no extra voltage booster circuit required).

### What are the pins on `BV1LB025EFJ-C`? (`HTSOP-J8`, p. 3)
- **Pin 1 (`IN`):** Tiny control signal from the car computer (`0 V` = OFF, `3.5–5 V` = ON).
- **Pins 2–4 (`N.C.`):** Not connected.
- **Pins 5–8 (`GND`):** Ground return (where current exits to the car chassis).
- **Metal belly pad (`EXP-PAD = OUT / DRAIN`):** Connects to the bottom of the fuel injector coil. **Important:** Unlike many chips where the bottom metal pad is Ground, on this chip the pad switches up to **`42–54 V`**!

---

## 2. The 5 Simple Physics Laws Behind Everything in This Project

Every chart, slider, SPICE file, and table in this toolkit comes from just **five basic rules**.

---

### Law 1 — Ohm's Law & Heating (`P = I²·R`)

- **Everyday analogy:** Rubbing your hands together creates friction heat. Electric current pushing through a wire or switch creates friction heat too — and heat grows with the **square** of current (double the current → **4×** the heat!).
- **Exact formula:**
  $$P_{\text{cond}} = I^2 \cdot R_{\text{DS(on)}}(T_j), \qquad R(T) = R_{25}\,[1 + \alpha\,(T - 25)]$$
- **Two opposite temperature surprises (super common review question!):**
  1. **Inside the silicon switch (`R_DS(on)`):** When the chip heats up from `25 °C → 150 °C`, silicon gets *harder* for electrons to cross (`α_typ = 0.00608 /°C`), so `R_DS(on)` jumps **`1.76×`**:
     - `25.0 mΩ @ 25 °C → 44.0 mΩ @ 150 °C` (typical, p. 9 Fig. 6)
     - `32.5 mΩ @ 25 °C → 62.5 mΩ @ 150 °C` (`1.92×` max corner!)
  2. **Inside the copper injector coil (`R_coil`):** Copper wire also drops resistance when **cold** (`α_Cu = 0.00393 /°C`). On a freezing **`−40 °C`** winter morning:
     $$R_{\text{coil}}(-40\,^\circ\text{C}) = 3.2\,\Omega \times [1 + 0.00393 \times (-40 - 25)] = 2.38\,\Omega$$
     Because resistance dropped by **`26%`**, the coil draws **much more current** — turning a cold coil into the worst-case magnetic spike!
- **Worked example (High-I Solenoid at `3.52 A`):**
  At `T_j = 150 °C` (`44 mΩ`), instantaneous conduction heat is $3.52^2 \times 0.044 = 0.55\text{ W}$ (only **`1.8%`** of total cycle loss — see why Law 2 dominates next!).

---

### Law 2 — The Inductor Kick ("Water Hammer") & Active Clamp

- **Everyday analogy:** Imagine water rushing fast down a garden pipe, and you **slam** the tap shut. Moving water has momentum, so pressure slams violently against the tap — plumbers call that *water hammer*. An inductor coil (`L`) does the exact same thing with electricity: it resists any sudden drop in current.
- **Exact formula:**
  $$V = L \cdot \frac{dI}{dt}$$
  If you try to drop current `dI` to zero instantly (`dt → 0`), voltage `V` shoots toward hundreds or thousands of volts and destroys the switch!
- **How Active Clamp saves the chip (p. 9, Fig. 8):**
  Inside `BV1LB025EFJ-C`, a built-in Zener diode chain watches the `OUT` pin. When `OUT` tries to shoot above **`42–54 V` (`V_OUT(CL)`)**, the Zener chain gently turns the `LDMOS` switch **partially back ON** — like opening a spring-loaded pressure-relief valve. Current drops smoothly to `0 A` while voltage stays safely pinned at `V_CL`.
- **Where does the coil's energy go?**
  The magnetic field inside the coil stores energy:
  $$E_{\text{mag}} = \frac{1}{2} L I_0^2$$
  During active clamping, **most of that energy turns into heat directly inside the chip!**
- **Why designers care (High-I Solenoid example):**
  For a `15 mH, 3.2 Ω` coil at `I₀ = 3.52 A`:
  $$E_{\text{mag}} = \frac{1}{2}(0.015)(3.52)^2 = 92.9\text{ mJ}$$
  Compare that to conduction loss (`2.05 mJ`) and switching ramp loss (`1.15 mJ`): the **turn-off clamp pulse is over `97%` of all silicon heat** per cycle!

---

### Law 3 — "Headroom" & Why `42 V` Runs Hotter Than `54 V`

This is the single most counter-intuitive idea in IPD design — once you see it, you'll never forget it.

- **Everyday analogy:** Imagine stopping a truck rolling **downhill**:
  - The **car battery (`V_BAT = 14 V`)** is gravity, *pushing current forward*.
  - The **Active Clamp (`V_CL = 42 V`)** is your brake pedal, *pushing backward*.
  - Your **net stopping force** is **Headroom**:
    $$\text{Headroom} = V_{\text{CL}} - V_{\text{BAT}}$$
- **Why the battery keeps adding heat:**
  While the chip holds `OUT` at `V_CL` for time `t_demag`, the battery keeps pushing current *through* the coil and *into* the chip. So total energy entering the system during turn-off is:
  $$E_{\text{mag}} + E_{\text{bat}} = E_{\text{CL}} + E_{R,\text{coil}}$$
  Ignoring coil wire resistance for a quick mental estimate gives the famous **Battery Factor**:
  $$E_{\text{CL}} \approx E_{\text{mag}} \times \frac{V_{\text{CL}}}{V_{\text{CL}} - V_{\text{BAT}}}$$
- **Worked example (assuming `E_mag = 50 mJ`):**
  - Normal battery (`14 V`), **min clamp (`42 V`)**: Headroom = `28 V` → Factor = `42 / 28 = 1.50×` → Chip eats **`75.0 mJ`** (`+25 mJ` extra from battery!).
  - Normal battery (`14 V`), **max clamp (`54 V`)**: Headroom = `40 V` → Factor = `54 / 40 = 1.35×` → Chip eats **`67.5 mJ`** (`+17.5 mJ` extra!).
  - Jump-start (`24 V`), **min clamp (`42 V`)**: Headroom = `18 V` → Factor = `42 / 18 = 2.33×` → Chip eats **`116.7 mJ`** (more than **double** the coil's own energy!).
- **Exact formula with coil resistance included** (used in Tab 2, Tab 5, and [bv1lb025_analyzer.py](../analysis/bv1lb025_analyzer.py)):
  $$t_{\text{demag}} = \frac{L}{R_L}\ln\!\left(1 + \frac{I_0 R_L}{V_{\text{CL}} - V_{\text{BAT}}}\right), \qquad E_{\text{CL}} = V_{\text{CL}}\frac{L}{R_L}\left[I_0 - \frac{V_{\text{CL}} - V_{\text{BAT}}}{R_L}\ln\!\left(1 + \frac{I_0 R_L}{V_{\text{CL}} - V_{\text{BAT}}}\right)\right]$$
- **Key takeaway:** **`42 V` (`V_CL,min`) is ALWAYS the hottest silicon corner**, while **`54 V` (`V_CL,max`) forces engineers to build a higher breakdown voltage transistor (`BV_DSS > 54 V`)!** That's why datasheets have a min–max clamp window.

---

### Law 4 — Thermal Ohm's Law (`ΔT = P × θ_JA`) & the 4-Stage Foster Model

- **Everyday analogy:** Think of heat leaving the chip like water leaving a bucket through a pipe:
  - Heat power **`P`** (watts) = water flow rate.
  - Temperature rise **`ΔT = T_j − T_A`** (°C) = water pressure needed.
  - Thermal resistance **`θ_JA`** (°C/W) = how narrow the pipe is!
- **Exact formula:**
  $$T_j = T_A + P_{\text{avg}} \cdot \theta_{JA}$$
- **Worked example (Engine bay air `T_A = 85 °C`, max operating `T_j = 150 °C`, power `P = 1.5 W`):**
  - On a **4-layer board (`2s2p`, `θ_JA = 23.3 °C/W`)** — wide firehose:
    $$T_j = 85 + 1.5 \times 23.3 = 120.0\,^\circ\text{C} \quad (\text{SAFE! Max } P = 2.79\text{ W})$$
  - On a **2-layer board (`2s`, `θ_JA = 34.0 °C/W`)** — medium pipe:
    $$T_j = 85 + 1.5 \times 34.0 = 136.0\,^\circ\text{C} \quad (\text{SAFE! Max } P = 1.91\text{ W})$$
  - On a **1-layer board (`1s`, `θ_JA = 121.7 °C/W`)** — thin drinking straw:
    $$T_j = 85 + 1.5 \times 121.7 = 267.6\,^\circ\text{C} \quad (\text{OVERHEATS! Max } P = 0.53\text{ W})$$
  - Moving `1s → 2s2p` multiplies safe steady power by **`5.2×`** using the **exact same chip**!
- **Why a "4-Stage Foster RC Model" (`Z_θJA(t)`, Page 8)?**
  A `1 ms` clamp spike doesn't have time to warm up the whole circuit board — it only heats a microscopic thin layer of silicon first! So we chain 4 thermal RC steps together (matching p. 8 of the datasheet):
  1. **Stage 1 (`τ₁ = 0.35 ms`):** Tiny `LDMOS` hotspot (warms up instantly!).
  2. **Stage 2 (`τ₂ = 12 ms`):** Silicon die spreading to the metal `EXP-PAD`.
  3. **Stage 3 (`τ₃ = 0.50 s`):** `EXP-PAD` spreading into PCB copper planes.
  4. **Stage 4 (`τ₄ = 22–40 s`):** Entire PCB cooling into surrounding air.

---

### Law 5 — Built-In Bodyguards & Their Hidden Catches

1. **`OCP` — Overcurrent Protection (`I_OUT(LIM) = 35 / 50 / 65 A`, p. 9 Fig. 17):**
   If a frayed wire shorts the injector straight to `+12 V`, current would explode past `100 A`. `OCP` caps it at `~50 A` typ (`abs max 35 A inside limited`) so the chip survives long enough for thermal protection to step in. *(Note: `12 V × 50 A = 600 W` momentarily!)*
2. **`Dual TSD™` — Two Thermometers Inside One Chip (p. 9, Fig. 20 p. 18):**
   - **Absolute `TSD`:** Trips OFF if the hotspot hits **`180 °C` typ** (`150 °C min`), turns back ON after cooling to **`160 °C`** (`20 °C` hysteresis so it doesn't chatter rapidly).
   - **Dynamic `ΔTj`:** Trips OFF if the power switch suddenly jumps **`75 °C` hotter** than the nearby control block, turns back ON at **`45 °C`** (`30 °C` hysteresis). Catches sudden short circuits way faster than waiting for the whole die to reach `180 °C`!
3. **`Caution 3` — The Crucial Exception (p. 4 & p. 19 Note 9):**
   > *During Active Clamping, Dual TSD does **NOT** work!*
   Why? Turning OFF the switch during an inductive spike would defeat the clamp and let voltage shoot up destructively. Therefore, **staying inside Figure 1 `E_AS` (`220 mJ @ 4 A, 25 °C` → `140 mJ @ 4 A, 150 °C`) is the ONLY protection during clamp turn-off!**
4. **`I_IN(H2)` — The Clever Pin-Saving Fault Flag (p. 9):**
   Because the tiny 8-pin package has no spare `ST` (status) pin, the chip signals faults on the **`IN` pin itself**: normal ON draws **`I_IN(H1) = 85 µA` typ** (`170 µA max`), while `OCP` or `TSD` jumps it up to **`I_IN(H2) ≤ 1000 µA` (`1 mA`)**!
5. **`Note 10` — Negative `OUT` Parasitic BJT & the `330 Ω` Trap (p. 9 × p. 20 Figs. 21–22):**
   If ground bounces so `OUT` drops below **`−0.3 V`**, a hidden parasitic transistor inside the silicon pulls current straight out of the MCU's `IN` pin. Page 20 recommends adding **`R_IN ≥ 330 Ω`** in series to protect the MCU. **The cross-page catch:** during a fault, `1 mA × 330 Ω = 0.33 V` drop! On a `3.3 V` MCU, `V_IN` drops to **`2.97 V`** — below the `3.5 V` max threshold (`V_IN(TH) max`, p. 9), risking fault chatter! On a `5.0 V` MCU, `4.67 V ≥ 3.5 V` passes cleanly.
6. **`OLD` — Open Load Detection (Not on `BV1LB025EFJ-C`, relevant to injector siblings):**
   `OLD` detects if a fuel-injector plug vibrates loose while OFF. `BV1LB025EFJ-C` omits `OLD`, but any sibling fuel-injector IPD that includes `OLD` must size its OFF-state test current safely above maximum leakage **`I_OUT(L) = 50 µA max @ 150 °C, 18 V`** (p. 9 Fig. 7), otherwise hot leakage looks like a plugged-in coil!

---

## 3. How Senior Analog VLSI Architects Actually Design This Chip

Before anyone draws a single transistor in layout, architects walk through this **6-step top-down reasoning** (interactive in **Tab 3**):

1. **Step 1 — Package Power Budget (`P_max`):** How much heat can `HTSOP-J8` dump into `85 °C` air before reaching `150 °C`?
   $$P_{\max} = \frac{T_{j,\max} - T_{A,\max}}{\theta_{JA}} = \frac{150 - 85}{23.3} = 2.79\text{ W}\quad(\text{on } 2s2p)$$
2. **Step 2 — Power Law (`P = I²·R`) + Hot-to-Cold Scaling:** From `P_max`, compute maximum allowed hot resistance `R_DS(150 °C) ≤ P_max / (I²·D)`. Then **divide by `1.76`** because the datasheet measures `R_DS(on)` at `25 °C` (`25 mΩ → 44 mΩ`).
3. **Step 3 — Voltage Class & Silicon Area:** Because `V_OUT(CL)` can reach **`54 V` max**, transistor breakdown `BV_DSS` must exceed `54 V` (even when cold at `−40 °C`). Die area follows the process figure of merit `R_on,sp`:
   $$A_{\text{FET,cond}} = \frac{R_{\text{on,sp}}}{R_{\text{DS(on)}}(25\,^\circ\text{C})}$$
4. **Step 4 — ★ Clamp-Energy Loop-Back (The Real Test!):** Inject repetitive clamp power $P_{\text{CL,avg}} = E_{\text{CL}} \cdot f_{\text{inj}}$ (`f_inj = RPM / 120` for a 4-stroke engine cylinder) and check single-pulse `E_CL` vs. Figure 1 `E_AS`. If clamp steals `> 50%` of `P_max` or exceeds `E_AS`, the chip is **Clamp-SOA Limited** — you **must loop back to Step 3 and grow silicon area** even if `R_DS(on)` already passed!
5. **Step 5 — Protection & Diagnostics:** Set `OCP` comfortably above peak injector current (`35–65 A`), set Dual `TSD™` thresholds (`180/160 °C`, `Δ75/45 °C`), and keep `OLD` threshold above `I_OUT(L) = 50 µA` on variants that add `OLD`.
6. **Step 6 — Gate Drive & PCB Layout:** Tune slew rate (`0.3 V/µs`) for EMI vs. switching loss, isolate `EXP-PAD = OUT`, place thermal vias (`1.2 mm` pitch / `0.3 mm` Ø, p. 6–7), keep Star-Ground clean (Note 2), and check `R_IN ≥ 330 Ω` drop on `IN`.

---

## 4. Complete A-to-Z Glossary (Where Every Term Comes From)

| Term / Symbol | Full Name / Origin | Plain-English Meaning | Citation & `BV1LB025EFJ-C` Value |
| :--- | :--- | :--- | :--- |
| **`AEC-Q100 G1`** | Automotive Electronics Council Grade 1 | Certified for harsh car temperatures (`−40 to +150 °C` operating) | p. 1 |
| **`BV_DSS`** | Drain-Source Breakdown Voltage | Voltage where the transistor breaks down if unprotected | Must exceed `V_CL,max = 54 V` |
| **`Caution 3`** | Datasheet Warning Note | Dual TSD is **disabled** during Active Clamp turn-off | p. 4, p. 19 Note 9 |
| **`Dual TSD™`** | Dual Thermal Shutdown | Absolute (`180/160 °C`) + dynamic (`Δ75/45 °C`) over-temp cutoff | p. 9, Fig. 20 (p. 18) |
| **`E_AS` / `E_AR`** | Avalanche Energy (Single / Repetitive) | Max safe heat pulse (single shot vs. repeated billions of times) | p. 4 Fig. 1: `220 mJ` (`25 °C`), `140 mJ` (`150 °C`) @ `4 A` |
| **`E_bat`, `E_mag`, `E_CL`** | Battery / Magnetic / Clamp Energy | Turn-off energy balance (`mJ`): coil + battery = chip + wire heat | Physics (Tabs 0, 2) |
| **`EXP-PAD`** | Exposed Metal Bottom Pad | Heat-spreading pad soldered to PCB — **connected to `OUT`, not GND!** | p. 3, 6–7 |
| **`f_inj`** | Injection Frequency | Pulses per second on 1 cylinder in a 4-stroke engine (`RPM / 120`) | e.g., `3600 RPM = 30 Hz` |
| **`Headroom`** | `V_CL − V_BAT` | Net braking voltage fighting the battery during turn-off | Smaller = hotter chip |
| **`HTSOP-J8`** | 8-pin Heat-sink Thin Small Outline Pkg | Compact `4.9 × 6.0 × 1.0 mm` automotive surface-mount chip | p. 1, 22 |
| **`I₀` / `I_OUT(START)`** | Peak Turn-Off Current | Coil current right when OFF begins (`E_mag = ½LI₀²`) | p. 4 Fig. 1 (`1–5 A`) |
| **`I_IN(H1)` / `I_IN(H2)`** | Input Current (Normal / Fault) | `IN` pin current jumps during `OCP`/`TSD` to signal MCU (no `ST` pin) | p. 9: `85 (170) µA` / `≤ 1000 µA` |
| **`I_OUT(L)`** | Off-State Output Leakage | Tiny trickle current leaking when switch is OFF (`OLD` floor!) | p. 9 Fig. 7: `0.5 µA` (`25 °C`), `50 µA max` (`150 °C`) |
| **`I_OUT(LIM)` (`OCP`)** | Overcurrent Limit | Current ceiling protecting against short circuits to battery | p. 9 Fig. 17: `35 / 50 / 65 A` |
| **`IPD`** | Intelligent Power Device | Smart power switch combining `LDMOS` + protection on one die | p. 1 |
| **`LDMOS`** | Laterally Diffused MOSFET | High-voltage power transistor suited for `BCD` automotive chips | Internal switch |
| **`OLD`** | Open Load Detection | Detects unplugged injector wire when OFF *(absent on `BV1LB025EFJ-C`)* | Multi-ch injector siblings |
| **`R_DS(on)`** | Drain-to-Source ON Resistance | Small resistance creating `I²·R` heat when ON; grows hot (`1.76×` typ) | p. 9 Fig. 6: `25 → 44 mΩ` typ |
| **`R_IN`** | External Input Series Resistor | Protects MCU `IN` pin if `OUT < −0.3 V` activates parasitic BJT | p. 20 Note 10: `≥ 330 Ω` |
| **`R_on,sp`** | Specific On-Resistance (`mΩ·mm²`) | Silicon efficiency linking target `R_DS(on)` directly to die area | Process FoM (Tab 3) |
| **`SOA`** | Safe Operating Area | Combined voltage/current/energy/temperature safe boundary | Tabs 2, 5 |
| **`SR_ON` / `SR_OFF`** | Slew Rate (`V/µs`) | Controlled ramp speed cutting EMI noise (`t_ON=50 µs, t_OFF=60 µs`) | p. 9 Figs. 13–18: `0.3 V/µs` typ |
| **`t_demag`** | Demagnetization Time (`ms`) | Duration the Active Clamp stays ON bringing current down to `0 A` | Physics (Tabs 1, 2, 5) |
| **`T_A`, `T_j`, `θ_JA`** | Ambient / Junction Temp / Thermal Res. | Air temp, silicon hotspot temp, and DC resistance to air (`°C/W`) | p. 5–7: `121.7 / 34.0 / 23.3 °C/W` |
| **`V_OUT(CL)`** | Active Clamp Voltage | Clamped drain voltage ceiling during inductive turn-off | p. 9 Fig. 8: `42 / 48 / 54 V` |
| **`Z_θJA(t)`** | Transient Thermal Impedance | Time-dependent thermal resistance modeled by 4-stage Foster RC | p. 8 (Tab 4) |

---

## 5. "If Someone Asks You in a Review..." (7 Plain-English Q&A Cards)

1. **Q: Why is `−40 °C` part of your *worst-case heat* corner?**
   **A:** Because copper coil resistance drops by `~26%` at `−40 °C` (`α_Cu = 0.00393 /°C`), so the coil pulls more current `I₀`. Since magnetic energy grows as `I₀²`, a freezing winter coil hits the chip with the biggest single-pulse clamp spike (`209.9 mJ` in our Triple Worst corner!).

2. **Q: Wait — why does `42 V` clamp make the chip *hotter* than `54 V` clamp?**
   **A:** Because the battery (`14–24 V`) keeps pushing from the top while the clamp brakes from the bottom. At `42 V`, net braking headroom (`42 − V_BAT`) is smaller, so stopping takes longer and the battery pumps extra energy directly into the chip (`V_CL / (V_CL − V_BAT)`).

3. **Q: Why doesn't `Dual TSD™` save the chip if my coil pulse is too big?**
   **A:** Datasheet **Caution 3 (p. 4 & p. 19)** explicitly states TSD does **not** operate during Active Clamping. If you shut the switch OFF during an inductive spike, voltage shoots up destructively — so staying inside **Figure 1 `E_AS`** is mandatory.

4. **Q: What's the difference between `R_DS(on)`-limited and Clamp-SOA-limited?**
   **A:** If normal conduction (`I²·R`) uses most of your power budget, you grow the transistor just to lower `R_DS(on)`. If turn-off inductive clamping (`E_CL`) steals `> 50%` of `P_max` or breaks `E_AS`, you're **Clamp-SOA limited** — you have to enlarge the silicon die beyond what `R_DS(on)` alone needs!

5. **Q: Why did you care so much about `1s` vs `2s2p` PCB?**
   **A:** On the exact same `HTSOP-J8` package, `θ_JA` drops from `121.7 °C/W` (`1s`) to `23.3 °C/W` (`2s2p`) — giving **`5.2×` more steady power budget**! In our `High-RPM Hot` check, `2s2p` passes at `139.2 °C`, while `1s max` hits `174.4 °C` (above the `150 °C` operating limit).

6. **Q: How does the car computer know a fault happened if there is no `ST` status pin?**
   **A:** Smart pin-saving trick on **p. 9**: normal ON draws `I_IN(H1) = 85 µA` typ, while `OCP` or `TSD` raises `IN`-pin current up to **`I_IN(H2) ≤ 1000 µA`**.

7. **Q: What is the standout finding you brought to the table from reading the whole PDF?**
   **A:** Cross-checking **p. 9 (`I_IN(H2) = 1 mA max`)** against **p. 20 Note 10 (`R_IN ≥ 330 Ω`)** shows a **`0.33 V` drop** during faults (`1.0 V` at `1 kΩ`). On a **`3.3 V` MCU**, `V_IN` falls to **`2.97 V < 3.5 V`** (`V_IN(TH) max`), creating a fault-chatter risk — whereas `5 V` logic stays safely at `4.67 V`. Plus **Tab 5** packages everything into an instant `252`-cell FAE Go/No-Go heatmap!
