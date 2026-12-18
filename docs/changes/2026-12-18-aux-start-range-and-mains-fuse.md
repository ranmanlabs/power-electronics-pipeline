# Aux flyback sized for start-up before the PFC; a real part for the mains fuse F1

Date: 2026-12-18. Two loose ends from the aux BOM work, closed.

## 1. The auxiliary flyback is now sized from 242 V, not 300 V

**What was wrong.** The workbench sized the aux flyback for 300–450 V, the regulated range of the 400 V link. But the aux supply has to start first: it powers the controller that starts the PFC. Before the PFC runs, the link is only the rectified mains. At the lowest mains (180 V rms) that is about 180 × √2 × 0.95 ≈ 242 V. The board's design notes already said so ("it starts, but the workbench input range should be widened"). The transformer was checked at 242 V by hand, but the workbench's own checks (the DCM margin, the Monte Carlo corner, the output capacitor) never looked below 300 V.

**What changed.**
- `workbench/engine/system.js`: the flyback's lowest input is now the lower of the link minimum and the pre-PFC bus (from the source's lowest mains, √2, less 5 % ripple). The value is also handed on as `Vin_prePFC`, so the board, the transformer and the bring-up plan all use the same figure and none of them repeats the 180 V formula.
- Study `induction-heater-2026-12-18.json`:
  - The maximum duty at the lowest input goes from 0.20 to 0.25. Sizing the inductance at 242 V with the old 0.20 would have cut it by a third and raised the peak current. At 0.25 the inductance, peak current and turns barely move.
  - The flyback switch rating is now the fitted part's, 900 V (STW6N90K5), instead of the 1200 V that was assumed.
- `magnetics/flyback/t1.py`, `hardware/kicad/aux-flyback/design.py` and `bringup/aux-flyback/plan.py` read `Vin_prePFC` from the study.

**Results** (workbench, same study):

| | Before | After |
|---|---|---|
| Lowest input the flyback is sized for | 300 V | 241.8 V |
| D + D2 at the lowest input (DCM margin) | 0.60 at 300 V | 0.65 at 242 V |
| Monte Carlo worst corner D + D2 | 0.685 | 0.743 |
| Switch peak against derated limit | 675 V vs 960 V (1200 V part assumed) | 675 V vs 720 V (900 V part fitted) |
| Output capacitance needed | 503 µF | 469 µF (2 × 470 µF fitted) |
| T1 primary | 154 turns, 2.44 mH | 155 turns, 2.48 mH (all T1 checks pass; 311 mT at the worst current limit against 312 mT) |

The board itself is unchanged: same parts, same layout. ERC, DRC and the schematic-to-board check are clean. Only T1's value field and the figures in the design notes moved.

The T1 winding sheet and the bring-up plan's windows have been regenerated. Lp is now 2.48 mH ± 5 % and the ratio 8.16. The drain-voltage limit stays 720 V.

**Still to check.** The flux at the worst current limit is 311 mT against a 312 mT limit (80 % of N87's 390 mT at 100 °C). This was already the case at 308 mT. It is the transformer's tightest figure, so measure Lp and the current-limit trip on the first samples.

## 2. Mains fuse F1: the search found nothing; now it finds nine

**What was wrong.**
- The search only asked Digi-Key for "fuse 16A 300VAC" and "fuse 16A 250VAC time delay". Mains fuses are catalogued at 250 V, then at 400 V and above. No 16 A fuse is listed at 300 V, and the 250 V ones are rightly refused for 277 V mains. So every result failed.
- The inrush check was only a note ("compare the I²t on the datasheet"), so even a found fuse would not have been checked against the switch-on pulse.

**What changed.**
- `parts/partsel/categories.py`:
  - Fuses are searched in each voltage class at or above the mains voltage (300, 400 and 500 V for 277 V).
  - The tool now reads the melting I²t and the speed (time-delay or fast) from the catalogue. Digi-Key gives the I²t as a bare number in A²s; `units.plain()` reads it.
- `workbench/engine/partsreq.js`: F1 gets two more requirements.
  - **Melting I²t ≥ pulse I²t / 0.29.** The switch-on pulse is the bulk capacitor charging through the cold NTC. Its I²t is I²·R·C/2 = 32.6² × 12 Ω × 4.3 mF / 2 = 27.5 A²s. A fuse that sees this at every switch-on (about 10,000 times in its life) should be loaded to no more than about 29 % of its melting I²t. That is the fuse makers' usual pulse guidance; confirm it with the chosen fuse's own pulse curve. So F1 needs at least 95 A²s. The estimate ignores the line and filter impedance, so it is on the safe side.
  - **Time-delay only.** A fast fuse with enough I²t (Schurter 8020.5080, 760 A²s) was the cheapest pick. It was refused, because the element of a fast fuse ages under repeated pulses and surges.

**Result.** Nine fuses meet every requirement. The proposal is the **Schurter 8020.5023.G**:
- 16 A, time-delay, 400 V AC, 6.3 × 32 mm;
- melting I²t 1400 A²s, 15 times the need;
- ₹137.72, 2993 in stock.

The Littelfuse 0477016.MXEP (5 × 20 mm, 500 V, axial leads for PCB mounting) is the choice if the power board would rather not have a holder.

**Still to check.** The 6.3 × 32 mm fuse needs a holder or PCB clips rated 16 A. That is chosen with the power board's footprints. Also check the breaking capacity against the prospective short-circuit current at the installation.

The 2 kW study now has 12 of 18 bought parts meeting every catalogued requirement (11 before). The remaining six are the "unverified" ones listed in the previous note; they wait for the power board.

## Tests

- Parts: 27 pass, including two new tests: reading I²t and speed; fuse searches skip voltage classes below the mains.
- Bring-up: 13 pass.
- Workbench reference checks: 25 of 25 pass. The workbench's own section summary is unchanged (2 of 5 sections pass). EMI fails on its own open items as before. The aux supply waits only on the OpenMagnetics cross-check of T1.
- Aux board `make.sh`: ERC 0, DRC clean (reviewed items only), 0 unconnected, 0 parity issues; fab zip rebuilt.
