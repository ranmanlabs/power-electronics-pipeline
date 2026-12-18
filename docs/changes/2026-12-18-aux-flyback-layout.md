# Auxiliary flyback PCB layout, 18 December 2026

**For:** Aman (system, auxiliary supply), Vaidahi (the supply feeds gate drive and control), and the reviewer who signs off power-stage layout
**Files:** `hardware/kicad/aux-flyback/`
- Board: `aux-flyback.kicad_pcb`
- Rules: `aux-flyback.kicad_dru`
- Fabrication zip: `out/aux-flyback-fab-revA.zip`
- Review images: `out/render-top.png`, `out/render-bottom.png`, `out/layout-preview.png`

> **Update, same day:** T1 is now designed and on the board (no placeholder): see `2026-12-18-aux-flyback-transformer.md`. The rest of this note stands.

## Summary

The schematic from the previous step is now a routed two-layer board, 120 × 80 mm. The board is **built by script from the same `design.json`**, so a change of value or part flows through to the board. One command does it all:

```
hardware/kicad/aux-flyback/make.sh            # needs KiCad 10, python3 and uv
```

It runs these steps in order:

1. design;
2. schematic;
3. ERC;
4. netlist check;
5. placement;
6. routing;
7. board;
8. DRC with zone refill;
9. Gerbers, drill, BOM, pick-and-place, and review images.

It stops at the first step that fails.

What KiCad's checks say about this board:
- **0 unconnected items.** Every connection in the schematic is routed.
- **The board matches the schematic.** Every footprint is linked to its symbol and every pad carries KiCad's own net name. The one exception is T1, below.
- **0 clearance errors** against rules written from the working voltage between each pair of nets (below).
- Two kinds of item are reviewed and expected; `drc_summary.py` fails the build on anything else:
  - **T1 placeholder:** T1 has no footprint until its core is chosen, so the board carries a 4-pin placeholder.
  - **46 "library not configured" warnings:** these only appear because KiCad here runs from its disk image without its library table. They go away when KiCad is installed.

**This is a draft for review. Do not order boards from it yet.** Power-stage layout needs an engineer's sign-off. The transformer is still a placeholder, and the router is a simple one (below).

## Clearances: by the voltage between two nets

Most PCB rules give each net one clearance. That is wrong here:
- C10 sits between CLAMP (675 V) and BUS_F (450 V), and the voltage across it is only 225 V;
- the drain swings from 0 to 675 V, so its worst case against the bus (450 V) is 450 V, not 675 V − 450 V = 225 V.

So `hvrules.py` gives each high-voltage net its peak against BUS−, lists the pairs whose difference is smaller, and sets the spacing from **IPC-2221B table 6-1, column B2** (external conductors, uncoated, below 3050 m).

| Working voltage | Spacing | Example pairs on this board |
|---|---|---|
| up to 30 V | 0.1 mm (we use 0.25) | control, gate drive, 18 V output |
| 31–150 V | 0.6 mm | CLAMP to CLAMP_MID, ST1 to BUS_F |
| 151–300 V | 1.25 mm | CLAMP to BUS_F (225 V), ST2 to bus |
| 301–500 V | 2.5 mm | bus to BUS− (450 V), DRAIN to bus |
| above 500 V | 0.005 mm/V | DRAIN or CLAMP to BUS− or control (675 V): **3.4 mm** |

The same table drives both the router and KiCad's design rules (`aux-flyback.kicad_dru`, one rule per pair), so what the router aims for is exactly what DRC checks.

The whole board is non-isolated, so these are **functional** clearances between conductors. Protecting people is the enclosure's job: nothing on this board may be touchable.

### Two reviewed exceptions: the part sets its own pin spacing

| Part | Why | Review |
|---|---|---|
| Q1 (TO-247) | Pins are 5.45 mm apart, so 2.95 mm between pads, where the table asks 3.4 mm for 675 V | TO-247 is rated by its maker for this. A TO-247 with a wider pin pitch, or bending the leads, is an option if the reviewer wants the full 3.4 mm |
| D1 (SMA) | 1.5 mm between pads, 675 V reverse | Use a part rated 1000 V in SMA. If the reviewer prefers, change the footprint to SMB/SMC or axial in `design.py`; the board rebuilds |

Inside these two parts' courtyards the rule is relaxed to 1.0 mm. Outside them, the full table applies.

### A finding the rules caught

J1, the DC-link input, was a 5.08 mm terminal block. DRC measured 2.48 mm between its pads, against the 2.5 mm needed for 450 V. **J1 is now a 7.5 mm-pitch block** (MetzConnect type 171 footprint). The 18 V output, J2, stays at 5.08 mm.

## Placement

Parts are placed by function (positions in `place.py`):

- **Primary switching loop:** C2 (film decoupling) → T1 pin 1 → T1 pin 2 → Q1 drain → Q1 source → R11 (current sense) → back to C2. It sits together in the upper middle and encloses about 15 × 17 mm. This loop carries the fast switching edges, so it is kept smallest.
- **Clamp (D1, C10, R13, R14):** in a row just below T1's drain pin, kept away from the control section.
- **Controller (U1) and its small parts:** bottom left, near Q1's gate and source, and away from the drain and clamp.
- **Input:** J1, the fusible resistor RF1 and C1 along the top.
- **Output:** the 18 V side on the right: D2, C11, C12, the bleed resistor R15 and J2.
- **Other parts:**
  - the start-up resistors R1–R3 run down the left edge;
  - the test points TP1–TP5 sit in a row along the bottom edge for probing;
  - there are four M3 mounting holes.

## Routing

The router, `route.py`, is written for this project. It works on a 0.25 mm grid over two layers, with 45° moves and vias, and enforces the clearance table for every pair of nets.

It routes nets in this order:
1. the switching loop and clamp;
2. start-up;
3. control;
4. BUS− last, which then gets a pour on both layers with thermal reliefs.

Track widths are 0.6 mm for HV nets, 1.0 mm for the power paths (BUS−, source, secondary, 18 V) and 0.3 mm for control. Currents are small: 0.38 A peak in the primary, 0.44 A out at 18 V (7.9 W).

It was used instead of Freerouting because Freerouting needs Java and a download, which this machine does not have. The trade-off: the router does not rip up and retry, and it does not optimise the route. KiCad's DRC is the judge of correctness, and **a person should still look at the routing**. The places to check are listed in the next section.

## What the reviewer should look at

1. **The switching loop.** Check its area and that C2 is as close to T1 and Q1 as the clearances allow.
2. **Q1 and D1 exceptions** (above): accept, or change the parts.
3. **T1:** the placeholder footprint must be replaced by the real bobbin once the core is chosen (OpenMagnetics step). Then rerun `make.sh` and the board re-places and re-routes.
4. **Heat:**
   - Q1 stands vertically in TO-247 with no heatsink: check its loss at the 65 kHz switching frequency.
   - The clamp resistors dissipate 0.68 W shared between two 2512 parts.
5. **Mechanical:** the board size, the mounting holes and the connector positions are placeholders until the enclosure is known.
6. **Board house:** the defaults are 1.6 mm FR-4 and 1 oz copper. Choose the house and check its minimums (0.25 mm space, 0.45 mm via drill).

## Fabrication outputs (`out/`)

| File | What |
|---|---|
| `aux-flyback-fab-revA.zip` | Gerbers (copper, mask, silk, paste, outline) with Protel extensions; Excellon drill (plated and non-plated separate) with drill maps; Gerber job file; BOM; pick-and-place |
| `render-top.png`, `render-bottom.png` | KiCad 3-D renders |
| `layout-preview.png` | Placement and routing by net, with HV nets in orange and red |
| `drc.rpt`, `erc.rpt` | The full KiCad reports |

The BOM in the zip lists footprints and ratings. Part numbers come from the parts-selection step (`parts/`) once the Digi-Key keys are in place. Test points are no longer counted as BOM items, since they are bare pads.

## Changes to earlier files

| File | Change | Why |
|---|---|---|
| `gen_sch.py` | Symbol UUIDs are fixed, derived from the reference designator | Random UUIDs broke the board's links to the schematic every time the schematic was regenerated |
| `gen_sch.py` | Test points are marked "not in BOM" | They are copper pads with nothing to buy |
| `design.py` | J1 footprint is now 7.5 mm pitch | The 450 V spacing, above |
| `.gitignore` | Ignores the router's intermediate files, `out/fab/` (it is inside the zip) and KiCad's local files | |
