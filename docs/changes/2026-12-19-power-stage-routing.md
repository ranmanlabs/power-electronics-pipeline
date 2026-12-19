# Power board routed: clearance rules, 4 layers, DRC clean (draft)

**Date:** 2026-12-19
**Board:** `hardware/kicad/power-stage`
**Status:** DRAFT. Not for ordering. The layout needs sign-off by a named engineer, and so does mains bring-up.

| Approved by | Date |
|---|---|
| | |

## What changed, in short

- The power board is fully routed: every connection, 1110 track segments, 202 vias, 4 copper layers.
- KiCad's design-rule check (DRC) passes on the saved copper, with the schematic cross-check. There are no clearance errors and 0 schematic mismatches. One item is reviewed and listed below.
- Every spacing on the board comes from one table (`hvrules.py`). KiCad checks it through a rule file the build writes.
- **A schematic bug was found and fixed:** the filtered neutral was not connected to anything.
- **Three part or placement changes** came out of the routing:
  - the mains terminal block is now 7.5 mm pitch;
  - the control connector J5 moved;
  - one capacitor in each driver leg stands upright.
- **Seven power nets were narrower than their current needs, three with 0.5 mm stretches on the power path.** These were fixed later the same day: see `2026-12-19-power-stage-widths.md`. Five short stretches (2–10 mm) remain open there.

## 1. Bug fix: the filtered neutral was not connected

**What was wrong.** The neutral after the EMI filter (net `N_C`) joined three pins: CX2.2, L3.4 and CY2.1. Nothing else used it. The neutral therefore never reached the line-frequency leg (Q5/Q6), and the PFC had no return path. ERC did not catch it, because each pin was connected to something.

**Fix.** `N_C` is now `AC_N`, so it is the same net as the slow leg's midpoint.

**So it cannot happen again.** `design.py` now has a path check (`check_paths`) that runs before `design.json` is written. It follows the series parts and fails the build when there is no path through them for any of these:
- mains in → line and neutral;
- line and neutral → each PFC switch node and the bus;
- the inverter switch node and the coil → the bus.

It also fails on any net with only one connection. The check fails on the old design ("no power path N_IN -> AC_N") and passes on the new one.

## 2. Clearance rules (`hvrules.py`)

Each net is given the range of voltage it can reach, measured against BUS- (the board's reference, which is rectified mains, **not** earth):

| Nets | Range vs BUS- | Why |
|---|---|---|
| BUS+ | 450 V | worst-case bus (link Vmax from the study) |
| SW_A, SW_B, HB_SW (switch nodes) | −42 … 462 V | bus × 1.1 plus 42 V ringing |
| Mains, AC_L, AC_N, K1 NC contact | 0 … 450 V | the totem-pole keeps line and neutral within the rails |
| RES_MID, COIL_B (resonant) | about −201 … 622 V | half the bus ± 384 V capacitor swing ± ringing |
| Gate-drive islands (BST, HO, gate) | 20 V above their switch node | bootstrap supply |
| Divider taps | their fraction of the chain | e.g. each 1 MΩ step of a 4-step chain carries about 112 V |
| Everything else | 0 … 20 V | |

**Spacing between two nets** comes from the largest voltage difference their ranges allow, using IPC-2221B B2 (external, uncoated):

| Voltage | Spacing |
|---|---|
| up to 30 V | 0.25 mm (our minimum) |
| 31–150 V | 0.6 mm |
| 151–300 V | 1.25 mm |
| 301–500 V | 2.5 mm |
| over 500 V | 0.005 mm/V (for example, HB_SW to COIL_B at 664 V needs 3.4 mm) |

**Distance to earth (PE, the heatsink, the screws)** is taken as creepage for basic insulation, assuming pollution degree 2 and material group IIIa:

| Nets | Distance to earth |
|---|---|
| mains and line | 3.2 mm |
| bus | 4.0 mm |
| switch and resonant nodes | 5.0 mm |

**OPEN (Aman):** these creepage figures are from memory and are not yet checked against the IEC 60664-1 table. TI's note SLUAAR5 gives 2.0 / 2.5 / 3.2 mm at 400 / 500 / 630 V, which looks like the material group I column, with group III about twice that. Please confirm the figures, and whether high-CTI laminate is wanted.

**OPEN (Aman):** under IEC 60335-1, functional insulation between live parts can be judged by the fault test with that spacing short-circuited. The between-net spacings above rely on that test.

**Relay K1, pin 12** (the normally-closed contact) is unused, but it is still at mains when the relay is open. It gets its own rule in the KiCad rule file, keyed on the pin rather than the net.

## 3. Four layers, with the bus as inner planes

**Decision:** 4 layers. Layer 2 (In1) is a solid BUS- plane and layer 3 (In2) a solid BUS+ plane, over the power and control area (x ≥ 54 mm). The outer layers carry signals and power pours.

**Why:** on 2 layers the first route left 76 connections unrouted. The BUS± tracks and pours cut the gate-drive area into islands. With the bus on planes, every BUS± pin joins through a via or its own hole.

**Cost:** a 4-layer board costs more than a 2-layer one. Please confirm this is acceptable before ordering.

## 4. Power copper

**Track widths:**
- power nets are routed 2.0 mm wide, the PFC phase nets 1.5 mm;
- the build adds a pour corridor around every power track on both outer layers, sized to the width the current needs (IPC-2221, 2 oz outer, 20 °C rise);
- pours join pads solidly, with no thermal reliefs. That carries current, but **it assumes wave or selective soldering**: hand soldering these pads will be hard.

**Width check:** `width_check.py` measures the copper across each power net's route, both layers added, every 1 mm. It skips the inside of the parts' own courtyards. It also skips narrow taps to the small pins of sensing and filter parts, which carry signal current; the router marks these taps. The current sensor U7 is not treated as a tap, because its pins carry the coil current.

Results are in `out/width-check.md`, and four nets are short somewhere: see "Open items".

## 5. Keep-outs and earth

- **Heatsink:** the heatsink band (x 70–230 mm, y 0–45 mm) has no copper on any layer. This assumes the heatsink is earthed and may touch the board, with a 5 mm copper-free gap to the switch row.
- **Mounting holes:** each has an 8.5 mm keep-out, which assumes the screws are earthed.
- **Mains terminal block J1** changed from 5.08 mm to 7.5 mm pitch: Phoenix 1987960 (219 in stock), or TE 282854-3 (1393 in stock).
  - **Why:** at 5.08 mm the earth and neutral pads were 2.9 mm apart, under the 3.2 mm creepage above. The first DRC run caught it.
  - The purchasing line and its notes are updated in `bom.py`.

## 6. Placement changes found while routing

- **Driver legs share one fixed pattern** (`LEG_TEMPLATE`): every part of a leg sits at the same offset from its driver.
  - The 5 V capacitor (`Cvcci`) now stands upright under the driver's 5 V pin.
  - Lying flat, it blocked the escape of the two PWM inputs on pins 1 and 2.
  - The boost diodes moved 1.8 mm away from the switch-node capacitor.
- **Mains and bus voltage dividers** are straight chains with 5 mm steps.
  - Each resistor is turned so that facing pads are on the same net. A step's voltage is then only across its own resistor, never across a gap to the next one.
  - The first DRC run caught resistors facing each other with pads two steps apart.
- **J5 (the 26-way control-board connector)** sits right of the heatsink end, with pin 1 (18 V) at the bottom.
  - Three other places were tried first. One shared corner left the pins boxed in. Another, between the bulk capacitors and C30, is 8.4 mm wide, and the connector shroud needs 10 mm.
  - The pinout is unchanged, so the control-board design is not affected.
- **J6 (the heatsink NTC)** moved to the top-right corner, next to the heatsink.

## 7. Router changes

The router is the aux board's grid router (0.25 mm grid, 45° moves, vias), with additions for this board in `power-stage/route.py`.

**Routing order:**
- switch nodes and line nets go first;
- then the bus fan-out vias, mains, earth, gates, the current-sense outputs and the driver supplies;
- then the other signals, shortest first;
- the J5 nets go last. In J5's left column the top row routes first; in the right column the bottom row routes first. That way each net takes the lane that does not block its neighbours.

**Rip-up and reroute:** when a connection fails, the nets whose copper fences it in are taken up and routed again after it. The result is kept only if fewer connections fail. This cleared the last two failures.

**Areas:**
- No full-width power or switch-node track may cross a gate driver or its logic side. One early route ran the 460 V PFC switch node past the PWM pins of U1 and U2. Only the narrow tap to the driver's own switch-node pin goes in.
- No wide power track may cross the divider block, and no mains track of any width below the divider's top row. Before this, the AC_N tap cut across the V_ACL chain.
- Every signal pin of a surface-mount IC has a short reserved lane straight out, so no other track can seal the pin in.
- Inside a strip round J5, each of its nets may only leave along its own pin row. Without this, one net could ring round the end of the header and trap the rest.

**Layers:** between J5 and the drivers, the switch nodes (HB_SW, SW_A, SW_B) and the line nets stay on the top copper. The control lines cross under them on the bottom copper, with the two inner planes in between.

**Diagnostics:** each failed connection reports the area it can reach. It also says whether the pin or its far end is the boxed-in one, or whether the search simply ran out of steps.

**Shared router:**
- The aux router's search estimate (`H_WEIGHT`) and step limit (`MAX_EXPAND`) are now settings. The aux board keeps its old values, and its routes are byte-for-byte unchanged.
- Two vias of one net a step apart (a layer change and straight back) are merged, because their holes would be too close to drill.

## 8. DRC (`out/drc.rpt`)

**How the pours are filled.** `build_pcb.py` saves the board with the pours unfilled. `make.sh` then fills them with `kicad-cli pcb drc --refill-zones --save-board`, which reads the rule file, and runs the real DRC on the saved copper **without** refilling. The board that would be plotted is therefore the board that was checked.

**Correction (later on 2026-12-19).** The first commit of this board (0be38e0) filled the pours in KiCad's Python before the rule file was loaded, so the fills used only the 0.2 mm board minimum. Its DRC looked clean only because the check refilled the pours itself. Run on the saved file without a refill, it gave 499 clearance errors, for example a BUS+ pour 0.3 mm from another net where 2.5 mm is needed. Fixed as described above.

**Result.** The run is `kicad-cli pcb drc --severity-all --schematic-parity`, without a refill. The build fails on anything not on the reviewed list. There are 0 clearance violations and 0 schematic parity issues, and one reviewed item:

| Item | Count | Why it is accepted |
|---|---|---|
| K1 pin 12 not connected | 1 | The relay's unused normally-closed contact has two pins, both numbered 12, joined inside the relay. No mains copper is added just to join them. |

(The 127 "library table not configured" notes are gone: KiCad's library table has now been set up on this machine.)

**Silkscreen:** 90 reference labels would sit on copper, on other labels or on other parts' outlines. The build moves these to the assembly (Fab) layer, so they appear on the assembly drawing instead.

## 9. Correction to the previous note

`2026-12-18-power-stage-board.md` said the split resonant capacitors' midpoint "is clamped to the rails". **That is wrong:** there are no clamp diodes. The midpoint swings about 384 V either side of half the bus, roughly −200 V to +620 V against BUS-. The note is corrected, and the clearance rules above use that range.

## Open items

1. **Copper narrower than needed** (`out/width-check.md`, measured on the correctly filled pours). *Update: fixed in `2026-12-19-power-stage-widths.md`. No power path is narrower than 2 mm now; five short stretches remain open there. The table below is the state before that fix.*

   Where full width did not fit, the router fell back to a 0.5 mm track. On three nets that fallback sits on the power path:

   | Net | Current, A rms | Needed | Narrowest | Length below | 0.5 mm track on the power path |
   |---|---|---|---|---|---|
   | HB_SW | 19.4 | 5.9 mm | 0.9 mm | 68 mm | 39 mm |
   | AC_N | 12.0 | 3.0 mm | 1.9 mm | 30 mm | 43 mm |
   | RES_MID | 19.4 | 5.9 mm | 3.7 mm | 10 mm | 21 mm (at the current sensor U7) |
   | COIL_B | 19.4 | 5.9 mm | 3.7 mm | 1 mm | 26 mm (at U7, mostly covered by pour) |
   | PE | 12.0 | 3.0 mm | 1.9 mm | 50 mm | none; 2 mm track, pour squeezed |
   | L_C | 12.0 | 3.0 mm | 2.1 mm | 23 mm | none; 2 mm track, pour squeezed |
   | L_D | 12.0 | 3.0 mm | 2.4 mm | 19 mm | none; 2 mm track, pour squeezed |

   The first version of this note listed only four short stretches. That was measured on the wrongly filled pours (section 8), which covered these gaps.

   **What is needed:**
   - stop the router falling back to narrow track on a power net's main path;
   - make room for HB_SW and AC_N at full width;
   - give U7 the copper its datasheet asks for.

   Whether PE needs the full 12 A width depends on the earth-continuity test current (Aman).
2. **Clearance and creepage figures:** confirm (Aman), as set out in section 2.
3. **4 layers:** confirm the cost.
4. **Heatsink and screws:** confirm they are earthed and that the keep-outs match the mechanics.
5. **Soldering:** solid pour connections assume wave or selective soldering.
6. **Toroid placeholders** (L1–L3, L10, L11): copper runs under their outlines. Confirm this once the real winding and mounting are known.
7. **Still to do after layout sign-off:** Gerbers and the bring-up plan.

## How to check this yourself

```
cd hardware/kicad/power-stage
./make.sh
```

It rebuilds everything from the study, schematic to DRC and width check, in about 2–3 minutes, and gives the same board every time. Open `power-stage.kicad_pcb` in KiCad 10 to inspect the layout.
