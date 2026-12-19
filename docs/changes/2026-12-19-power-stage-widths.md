# Power board: power tracks widened (draft)

**Date:** 2026-12-19
**Board:** `hardware/kicad/power-stage`
**Status:** DRAFT. Not for ordering. The layout needs sign-off by a named engineer, and so does mains bring-up.

| Approved by | Date |
|---|---|
| | |

## What changed, in short

- **No power path is narrower than 2 mm any more.** Before this change, three power nets had 0.5 mm tracks on their main current path, 21–43 mm long. At these currents such a track would overheat.
- The 12 A mains nets are routed at their full needed width.
- The 19.4 A nets get a wider pour, the joins between each leg's two transistors get their own bottom-layer pour, and the current sensor U7 gets copper over its pins.
- **DRC passes on the saved copper:** 0 violations, 0 schematic mismatches, one reviewed item (the relay's unused contact).
- **Five short stretches are still below the width their current needs, 2–10 mm long.** The worst is HB_SW: 4.0 mm of the 5.9 mm needed, over 5 mm. They are listed under "Still open". Accepting them or fixing them is a review decision.

## 1. What was wrong

The router laid each power connection at full width where it fitted. Where it did not, it fell back to a 0.5 mm track. That fallback was meant only for short taps to the small pins of sensing and filter parts. It also landed on the main current paths:

| Net | Current, A rms | Needed | 0.5 mm track on the power path |
|---|---|---|---|
| HB_SW (inverter switch node) | 19.4 | 5.9 mm | 39 mm |
| AC_N (neutral, line-frequency leg) | 12.0 | 3.0 mm | 43 mm |
| RES_MID (at the current sensor U7) | 19.4 | 5.9 mm | 21 mm |

The causes were these:
- each leg's two transistors are joined under the low-side gate pin, and there was no room for the join at full width;
- the current sensor U7 has small pins that carry the full coil current.

## 2. Track widths

| Nets | Track | Needed (IPC-2221, 2 oz, 20 °C rise) | How the rest is made up |
|---|---|---|---|
| 12 A mains and earth (L_*, N_*, AC_L, AC_N, PE) | 3.25 mm | 3.03 mm | none needed |
| 19.4 A coil and resonant nets (HB_SW, COIL_B, RES_MID) | 2.5 mm | 5.89 mm | pour on both outer layers |
| 6 A PFC phase nets | 1.5 mm | 1.17 mm | none needed |

**No narrow fallback on a power path.** If full width does not fit, a power connection may narrow to 2.0 mm and no further. If 2.0 mm does not fit either, the connection fails and rip-up works on it. Only a tap to a small pin of a sensing or filter part may still go down to 0.5 mm.

**Wider pour for the 19.4 A nets.** Their pour reaches a full needed width (5.9 mm) out from the track on each side. Where other copper boxes the pour in on one side, it widens on the other. The 12 A nets keep half that reach: their tracks are already as wide as they need. A wider reach for them was tried, and it took room from the earth pour.

## 3. Through-hole pins with close neighbours

**Width capped at the pin.** A 3.25 mm track does not fit centred on every pin. On the relay K1, whose pins are 5 mm apart, it would come within 2.4 mm of the neighbouring pin, against 2.5 mm required. The router now caps the track leaving a through-hole pin at the widest that fits round the pin's centre, clear of other nets' pads:
- K1 pins 11 and 14: 2.5 mm;
- CY1 and CY2: 2.0 mm;
- Q5 pin 3 and Q6 pin 2: 3.0 mm.

Their pours widen the copper beyond the pin.

**Router bug fixed: tracks spilling past their own pad.** The shared router let a track centre go anywhere on its own pad. A track wider than the pad could therefore start at the pad's edge and reach into a neighbour's clearance. DRC found two such spots, at K1 and at CY2. Now:
- a pad is passable only where the track keeps its clearance, or right at the pad's centre;
- a small surface-mount pin never carries a wider track through it.

**Router bug fixed: via merging used the net's full width.** When two vias of one net sat too close, the merge joined them with a short track at the net's full width. On AC_N that made a 3.25 mm stub beside R24's gate pin, which DRC flagged as a short to G_Q5. The merge now uses the width of the track it replaces.

## 4. The join between each leg's two transistors

In each switching leg, the high-side source and the low-side drain are joined on the bottom layer, under the low-side gate pin. The joins are:
- Q1–Q2 (SW_A);
- Q3–Q4 (SW_B);
- Q5–Q6 (AC_N);
- Q20–Q21 (HB_SW).

**What the join gets now:**
- **A reserved lane.** A strip 9.5 mm deep under the switch row is kept for the leg's own switch node on the bottom layer. No other net may route there, and no via may sit there. Before this, plane vias and gate tracks filled the strip, and the join either failed or detoured. HB_SW once ran 100 mm round the driver.
- **A gate strip.** On the top layer, the strip from the low-side gate pin down to its two resistors belongs to the gate tracks. The switch node may not use it.
- **Its own pour.** Each lane gets a pour of the switch node on the bottom layer, 11.5 mm deep, as far as other copper allows.

**The current a join carries.** A join carries one transistor's current, not the whole node current. In the inverter and in the line-frequency leg, each transistor conducts for half the time, so a join carries the node's rms current divided by √2:
- HB_SW: 13.7 A, needing 3.65 mm. This is the same figure `hvrules.py` already uses for the bus.
- AC_N: 8.5 A, needing 1.88 mm.

The PFC fast legs' duty varies over the line cycle, so their joins keep the full phase current. The width check applies these figures inside the lanes (`hvrules.JOIN_WIDTH`).

## 5. Current sensor U7

U7's primary pins are small, but they carry the coil current. Each primary pin group (COIL_B on pins 1–4, RES_MID on pins 5–8) now gets a copper pour from the pins 5 mm outwards. The power track joins the pour at full width instead of running a 0.5 mm track into each pin. COIL_B now measures 8.0 mm at its tightest; RES_MID is listed under "Still open".

Check this against the sensor datasheet's recommended footprint before sign-off.

## 6. Routing order and plane vias

**Order:**
- the BUS± pads of each leg's small parts fan out first: the gate pull-down resistors and the 18 V capacitors above the driver;
- then all gate nets route;
- then the other plane pads fan out;
- then the rest routes, as before.

Before this, the gate tracks walled in R20's and C67's ground pads, or plane vias crowded the gate resistors.

**Fan-out:**
- It keeps out of the reserved join lanes.
- It keeps out of the short escape lane in front of each IC pin. A BUS− via had sealed U2's disable pin.
- When there is no room for a via of its own, it runs a short track to the nearest copper that already reaches the plane: a via or a through-hole pin, never a mounting hole. These fan-out tracks carry a small part's return current, so the width check skips them like taps.

**J5's 5 V and 18 V pins** join their nets after J5's left column is routed. These supply nets route early, because they feed every driver. Their tracks to J5 had crossed the left column's exit, below its lowest signal row.

**Rip-up:**
- It now also lifts plane fan-outs that fence in a failed pin, and places them again afterwards.
- For a J5 net it tries two orders, the failed net first and then J5's row order, and keeps whichever helps.

**Result:** 1155 track segments, 199 vias, 0 connections failed. Two runs of `make.sh` give the same routes.

## 7. DRC

The run is `kicad-cli pcb drc --severity-all --schematic-parity` on the saved board, without a refill. It gives:
- 0 violations;
- 0 schematic parity issues;
- 1 reviewed item: K1 pin 12, the unused normally-closed contact, whose two pins are joined inside the relay.

## 8. Still open

From `out/width-check.md`, measured every 1 mm:

| Net | Needed | Tightest | Length below | Where (x, y mm) | Why |
|---|---|---|---|---|---|
| HB_SW | 5.9 mm | 4.0 mm | 5 mm | 233, 92 | The 5 V supply runs under the diagonal and changes layer with vias about 4 mm from the track's centre. Each via cuts the pour on both layers. |
| RES_MID | 5.9 mm | 5.1 mm | 6 mm | 218, 173 | Next to U7, between its two primary pin groups and its secondary side. |
| PE | 3.0 mm | 2.5 mm | 10 mm | 86, 150 | Most of the earth track is 2.0 mm: its connections start from Y-capacitor pins, capped at 2.0 mm (section 3). The pour widens it everywhere except here, where other copper takes the room. |
| AC_N | 3.0 mm | 2.9 mm | 2 mm | 56, 11 | Beside CY2's pin, which is capped at 2.0 mm. |
| L_C | 3.0 mm | 2.8 mm | 2 mm | 58, 111 | A short neck. |

**Tried and reverted:**
- Keeping every other net's tracks and vias clear of each power pour's full width. J5's control lines could then not leave the connector.
- Keeping only vias clear of the 19.4 A pours. The control-line bundle moved next to HB_SW's diagonal, and HB_SW was short over 16 mm instead of 5 mm.

**For review:**
- These are short necks between wide copper, and IPC-2221 widths are for long runs, but whether to accept them is the reviewing engineer's call. The cleanest fix for HB_SW is to move the 5 V supply's layer change away from the diagonal: a targeted edit at one place.
- Whether PE needs the full 12 A width depends on the earth-continuity test current (Aman).

## How to check this yourself

```bash
cd hardware/kicad/power-stage && ./make.sh
```

This prints the route count, the DRC summary and the width check. The check results are in `out/drc.rpt` and `out/width-check.md`.
