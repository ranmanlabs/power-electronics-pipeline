# Power board (draft): EMI filter, inrush, totem-pole PFC, half-bridge resonant inverter

**DRAFT. Not for ordering.** The schematic and the layout both need sign-off by a named engineer. Mains bring-up needs sign-off too. The board is **not isolated**: BUS- is the rectified mains, not earth.

One of the three boards (decided 2026-12-18):
- **This board:** everything at mains or bus potential that carries power.
- **The aux flyback** (`../aux-flyback`): supplies 18 V and 5 V through J3 and J4.
- **The control board** (not started): connects through the 26-way ribbon J5. It drives PWM, the driver enable and the relay, and reads the three currents and three voltages, the over-current flag and the heatsink NTC.

## Rebuild

```
./make.sh            # needs KiCad 10, Python, uv and node (SETUP.md); STUDY=<study.json> ./make.sh for another study
```

Each run goes through these steps, and none of them uses a hand-typed number:
1. Takes the study values, the board outline and edges, the heatsink keep-out and the part requirements from the workbench study (`study-power.json`, from `harness.js --power`).
2. Writes the circuit (`design.py` → `design.json`).
3. Writes the purchasing requirements.
4. Writes the schematic, then checks the netlist against the design and runs ERC (errors only).
5. Generates the in-house magnetics footprints.
6. Places the board and checks it for courtyard overlaps, parts off the board, and parts under the heatsink.
7. Routes it (`route.py`, about 2 minutes) with the clearance table from `hvrules.py`.
8. Builds the 4-layer board: tracks, power pours, the two inner bus planes, keep-outs and the KiCad rule file. kicad-cli then fills the pours with that rule file loaded and saves the board.
9. Runs KiCad's DRC on the saved copper (no refill) with the schematic-parity check (`drc_summary.py` fails on anything not on its reviewed list), then the copper-width check on every power net, then renders both sides.

The output is repeatable: the same inputs give a byte-identical board.

The live parts search is run by hand, because it needs the Digi-Key key in `parts/.env`:
```
cd ../../../parts && uv run python select_parts.py requirements/power-stage.parts.json
cd ../hardware/kicad/power-stage && python3 bom.py apply && ./make.sh
```

## Files

| File | What it is |
|---|---|
| `design.py` | The circuit: every part with its value, footprint and reason, from the study. Chosen part numbers are merged in from `chosen-parts.json`. |
| `bom.py` | Purchasing requirements per position (`req`) and taking the search's choice (`apply`). |
| `gen_sch.py`, `check_netlist.py` | Schematic (A1, one label per pin) and the netlist-against-design check. They reuse the aux board's scripts. |
| `gen_fp.py` | `power-stage.pretty`: placeholder footprints for the in-house toroids L1/L2 (40 mm), L3 (40 mm, 4 pins) and L10/L11 (47 mm). |
| `place.py` | Placement on the outline from the study. It reuses the aux board's placement and its checks. |
| `power-stage.unrouted.kicad_pcb`, `geometry.json` | The placed board, and its pads, courtyards and heatsink keep-out for the router. Not committed: `make.sh` writes them, identically each time. |
| `out/placement-top.png` | Top view of the placement. |
| `hvrules.py` | The clearance table: each net's voltage range against BUS-, spacing between any two nets (IPC-2221B B2), distance to earth, and the copper width each power net needs. Assumptions are marked OPEN. |
| `route.py` | The router: the aux board's grid router with this board's rules (see "How the router is set up" below). Writes `routes.json` (not committed). |
| `build_pcb.py` | Builds `power-stage.kicad_pcb` from the placement and the routes, and writes `power-stage.kicad_dru` (one KiCad rule per net pair from `hvrules.py`). |
| `drc_summary.py`, `out/drc.rpt` | KiCad's DRC report and its summary against the reviewed list. |
| `width_check.py`, `out/width-check.md` | Copper width across each power net's route (both layers) against the width its current needs. |
| `plot_geom.py`, `out/layout-preview.png` | A flat plot of pads and tracks by net, for review (`plot_geom.py out.png x0 y0 x1 y1` crops). |
| `out/routed-top.png`, `out/routed-bottom.png` | Renders of the routed board. |

## How the router is set up

- **Order:** the BUS± pads of each leg's small parts fan out first, then the gate nets; then the other BUS± fan-outs,
  switch nodes and line nets, mains, earth, the current-sense outputs, the 18 V and 5 V driver supplies, the remaining
  signals shortest first, and the nets to J5 last (J5's own 5 V and 18 V pins join after its left column).
- **Widths:** 12 A nets 3.25 mm, 19.4 A nets 2.5 mm plus a pour, PFC phases 1.5 mm. A power path narrows to 2.0 mm at
  most; only taps to small sensing and filter pins go to 0.5 mm. A through-hole pin with close neighbours caps the
  track leaving it at what fits round its centre.
- **Leg joins:** each leg's two transistors are joined on the bottom layer in a reserved lane under the switch row, with
  a bottom-layer pour; the top layer under the low-side gate is kept for the gate tracks.
- **Rip-up and reroute:** when a connection fails, the nets whose copper fences it in, and any plane fan-outs there, are
  taken up and routed again after it. The result is kept only if fewer connections fail.
- **Areas:**
  - no full-width power track crosses the mains dividers or a gate driver's logic side;
  - each pin of a surface-mount IC has a short reserved lane out;
  - J5's nets each leave along their own pin row.
- **Layers:** between J5 and the drivers, the switch nodes and line nets stay on the top layer, so the control lines cross under them on the bottom.

## Status

- **Done:**
  - schematic: ERC clean, netlist matches the design;
  - parts: 37 of 43 purchasing lines meet every catalogued requirement, and the other 6 are proposed with a datasheet check listed;
  - placement: 133 footprints on 250 × 180 mm, no overlaps, heatsink clear;
  - **routing:** every connection routed (4 layers);
  - **DRC:** clean on the saved copper with schematic parity, apart from one reviewed item.
- **Open:**
  - five short stretches (2–10 mm) of power copper are below the width their current needs, the worst HB_SW at 4.0 of
    5.9 mm over 5 mm (`out/width-check.md`; listed in `docs/changes/2026-12-19-power-stage-widths.md`). No power path
    is narrower than 2 mm;
  - the clearance and creepage figures need review by Aman (marked OPEN in `hvrules.py`);
  - Gerbers and the bring-up plan wait for the layout sign-off.

See `docs/changes/2026-12-18-power-stage-board.md`, `docs/changes/2026-12-19-power-stage-routing.md` and `docs/changes/2026-12-19-power-stage-widths.md` for the decisions and the open items.
