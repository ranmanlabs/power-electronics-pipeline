# Auxiliary flyback transformer T1, 18 December 2026

**For:** Aman (auxiliary supply), the transformer winder, and the reviewer who signs off the board
**Files:**
- `magnetics/flyback/t1.py`: the design script
- `magnetics/flyback/t1.json`: the result
- `magnetics/flyback/T1-winding-spec.md`: the sheet for the winder
- `hardware/kicad/aux-flyback/aux-flyback.pretty/`: the footprint, made by `gen_fp.py`

## Summary

T1 is now a real transformer and no longer a placeholder.

| Item | Choice |
|---|---|
| Core | TDK E 20/10/6 (EF 20) in N87, centre-leg gap 0.50 mm: a standard TDK part (B66311G0500X187 with B66311G0000X187) |
| Coil former | TDK B66206B1110T001, horizontal, 10 pins |
| Turns | 154 primary in two halves around 19 secondary |
| Result | Lp 2.44 mH, ratio 8.105 |

The schematic now uses a split-primary symbol, so the tap between the two primary halves is a real net. The board carries the former's own footprint, re-placed and re-routed.

KiCad's checks on the board:
- 0 unconnected items;
- 0 schematic-parity issues (previously 1, from the placeholder);
- 0 clearance errors.

The only items left are KiCad's global library table, which KiCad writes the first time it is opened.

**Draft for review.** Wind two samples and measure them (the tests are on the winding sheet) before the board is ordered.

## How it was designed

`t1.py` reads the workbench result: Lp 2.442 mH, ratio 7.98, 0.378 A peak, 65 kHz, 18 V at 0.44 A. It then takes these steps:

1. **Gap and turns from TDK's standard gaps.** It picks the first standard gap whose turn count keeps the core out of saturation at the **worst-case current limit**, not the normal peak. The worst-case limit is the controller's 1.1 V maximum threshold over the 1.8 Ω sense resistor, plus 70 ns of turn-off delay at 450 V, which gives 0.624 A.
   - The 0.25 mm gap would need 120 turns and reach 396 mT: saturated, since N87 holds 390 mT at 100 °C.
   - The 0.50 mm gap (AL 103 nH) needs 154 turns and reaches **308 mT**. That is within the 80% margin (312 mT), but only just, so check the samples' Lp.
   - At the normal peak, flux is 187 mT.
2. **Secondary turns:** 19, giving a ratio of 8.105 and a reflected voltage of 152 V. The study had 150 V, and the 225 V clamp is still 1.48 × the reflected voltage. D2 sees 73.5 V reverse.
3. **Winding build:** P1 (54 turns, 1 layer) | secondary (19 turns, 1 layer) | P2 (100 turns, 2 layers), with polyester tape between them.
   - Sandwiching the secondary halves the leakage field. The 1-D estimate is 18 µH, with about 27 µH allowed for leads and ends: **1.1% of Lp**. Without interleaving it would be 50 µH (2%).
   - The clamp was sized for 2%. The clamp resistors were left unchanged, so it now clamps lower, which is safe for the MOSFET.
   - The build is 1.99 mm of the former's 2.48 mm (80%), including 15% for bulge.
4. **Losses at the worst input (242 V, before the PFC starts):**
   - Copper loss uses Dowell's AC-resistance factor on each harmonic of the actual triangular currents: primary 68 mW, secondary 112 mW.
   - Core loss uses the iGSE method on the actual flux waveform, scaled from TDK's loss figure for this core (0.75 W per set at 200 mT, 100 kHz, 100 °C): 73 mW.
   - Total 253 mW, about **13 K** rise. The former is class F (155 °C).
5. **Current density:** 3.4 A/mm² primary (0.20 mm wire), 3.8 A/mm² secondary (0.56 mm wire). Both are under 5 A/mm².

Every check passes. The script exits non-zero if any fails, and `make.sh` now runs it first.

### Data, and what is assumed

| From the maker (checked) | Assumed (replace when better data is in hand) |
|---|---|
| TDK E 20/10/6 datasheet (10/22): Ae, le, Ve, gapped AL table, N87 loss point, coil former winding area, winding width and hole pattern | N87 Steinmetz exponents α 1.4, β 2.5: the core datasheet gives only one loss point |
| TDK N87 material datasheet: Bs 390 mT at 100 °C | Wire diameters over enamel: IEC 60317 grade 2 maxima |
| TI UCC28C44 (SLUS458I): current-sense thresholds and delay | Tape 0.055 mm with adhesive; 60 °C inside the appliance |

The TDK datasheet carries a withdrawal notice, but it covers other parts: the N27 0.09 mm gap, the T46 core, and the 12- and 14-pin right-angle formers. The N87 cores and the 10-pin horizontal former chosen here are not on it.

## Pins and polarity

The former's pins map to board pads by the schematic symbol's numbers. The winding sheet uses the former's own (moulded) numbers and gives the map:

| Former pin | Pad | Net | Winding end |
|---|---|---|---|
| 1 | 1 | BUS_F | P2 finish |
| 3 | 2 | T1 tap | P1 finish, P2 start |
| 5 | 3 | DRAIN | P1 start |
| 6 | 4 | SEC | S start |
| 10 | 5 | BUS− | S finish |

All windings go in the same direction. DRAIN, the tap and SEC rise together when the switch turns off, which puts the dots at BUS_F and BUS−, as the schematic note already said.
- The drain end starts the innermost layer, so the outer layers, at the quiet bus end, cover it.
- The five unused former pins are plain holes with no copper, so nothing sits between the high-voltage pads.

**Check one physical former against the footprint before ordering.** The pin numbering is read from TDK's drawing, a first-angle projection in which the view under the front view is the view from above.

## Board changes

- **Footprint:** `aux-flyback:TDK_B66206B1110T001_EF20_Horizontal_10pin`, in the project's own library (`fp-lib-table`). Holes are Ø1.1 mm (TDK recommends 1.0 +0.1 mm), pads Ø2.0 mm.
- **Keep-out under the core:** no tracks, vias or pour between the two pin rows. MnZn ferrite is treated as a conductor and sits about 2 mm above the board. The router respects the same keep-out, and it moved the bus track out from under the core.
- **Tap net:** `T1_TAP` has its own entry in `hvrules.py`. It is 225 V from BUS_F and from DRAIN, 450 V from the clamp and 563 V from BUS−.
- **Zone connections:** through-hole pads keep thermal reliefs; SMD pads now connect solid. A SOIC ground pin could only get one thermal spoke.
- **Clamp row:** moved down 1.5 mm, because the former is larger than the placeholder was.
- **Footprint source of truth:** `make.sh` now runs `t1.py` and `gen_fp.py` too, so a change in the study flows through to the transformer, footprint, schematic and board.

## Open

1. **Wind two samples and run the six tests on the winding sheet.** If Lp is off, adjust the gap, not the turns. The flux at the current limit is close to the 80% margin.
2. **Check the pin numbering on a physical former**, as noted above.
3. **Cross-check the design with OpenMagnetics** (`workbench/runner/om_runner.py`) when it is set up. This design uses the makers' data directly.
4. **Replace the assumed N87 loss exponents** with values fitted to TDK's material curves. The core loss is the most assumption-dependent number here, though it is small: 73 mW.
