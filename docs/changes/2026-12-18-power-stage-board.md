# Power board: schematic, parts and placement (draft)

Date: 2026-12-18. Step 2 of the hardware flow for the main power board. The workbench study goes in. Out come a checked schematic, a parts list from live Digi-Key stock and a placed board. **Draft, not for ordering.**

- **Agreed beforehand:** three boards (this power board, the aux flyback and a control board) and one heatsink with a fan along one board edge.
- **Still needs sign-off by a named engineer:** the schematic and the layout.

Folder: `hardware/kicad/power-stage/`. Rebuild everything with `./make.sh`.

## 1. Study changes: the parts did not fit, so the board was resized

**What was wrong.** A first fit check put the power parts on the provisional 190 × 140 mm board inside a 200 × 150 mm box.
- The parts needed about 360 cm² against 266 cm² of board. Allowing for spacing, about 550 cm² would have been needed.
- Most of the space went to the bulk capacitors. A 20 ms hold-up at 290 V needed 4.3 mF, which is ten 470 µF snap-ins.
- The single 0.43 µF resonant capacitor also needed a 650 V rating that no 37.5 mm part could carry with margin.

**What changed** (agreed: "Yes, go ahead"), in `workbench/tests/studies/induction-heater-2026-12-18.json`:

| Value | Before | After | Why |
|---|---|---|---|
| `sys.holdMs` | 20 | 0 | An induction hob has no reason to ride through a mains drop-out. With 20 ms gone, the bulk is sized by ripple alone. |
| `pfc.Cbulk_mF` | 4.3 | 1.41 | The ripple-only size. 4 × 470 µF 450 V gives 1.88 mF, covering the 1.69 mF needed with −20 % tolerance. Ripple is 12.1 V against the 20 V allowed. |
| `hbres.capTopology` | (single) | split | Two capacitors, bus+ to midpoint and midpoint to bus−. Each carries half the coil current (9.7 A rms each). *Corrected 2026-12-19:* the midpoint is **not** clamped to the rails (there are no clamp diodes); it swings about 384 V either side of half the bus, so roughly −200 V to +620 V against bus−. The routing rules use that range (see 2026-12-19-power-stage-routing.md). |
| `hbres.VcRating` | 650 | 1000 | The resonant-capacitor rating. 580 V peak is under the 800 V derated limit (it failed at 650 V). |
| `mech.boxL` × `boxW` | 200 × 150 | 260 × 190 | Gives a 250 × 180 mm board (450 cm²). |
| `mech.tallest` | 45 | 47 | The 47 mm PFC inductor. |

All the switches that sit on the heatsink use TO-247, so all eight are in one row on one heatsink. The workbench's 27 reference checks still pass.

These sections still fail or wait:
- **The EMI section** still fails on the varistor clamp. This was already known and is owned by Aman.
- **The other sections wait** because the enclosure and the OpenMagnetics designs are not confirmed.

The values marked provisional stay provisional: the hold-up, the bulk and the resonant capacitors (Aman and Vaidahi).

**New export.** `node workbench/tests/harness.js <study> --power study-power.json` writes:
- the EMI, PFC and inverter values;
- the board outline, its edges and the heatsink keep-out;
- the part requirements.

The board scripts read only this file, so no board number is typed by hand.

## 2. The circuit (`design.py`): 130 parts, 84 nets

| Block | What is on the board |
|---|---|
| Mains | J1 terminal block. F1 16 A time-delay fuse in clips. RV1 varistor. |
| EMI filter, 2 stages | CX1/CX2 X2 capacitors (1.5 µF). L1/L2 differential-mode chokes. L3 common-mode choke. CY1–CY4 Y capacitors (3.3 nF). R1/R2 X-capacitor discharge resistors. |
| Inrush | RT1 NTC, bypassed by K1, a 16 A relay. Its coil runs from 18 V and is switched by Q30. The control board drives Q30 through RLY_EN. |
| Totem-pole PFC, 2 phases | L10/L11 (518 µH). U5/U6 phase current sensors. Fast legs Q1/Q2 and Q3/Q4 (SiC). Line-frequency leg Q5/Q6. Bulk capacitors C10–C13. Film capacitors C14/C15. |
| Half-bridge inverter | Q20/Q21. DC-link capacitors C30/C31. Split resonant pair C20/C21. Coil lugs J20/J21 (M4). U7 coil current sensor with its fast over-current flag. |
| Gate drive | U1–U4, one UCC21520 per leg. Each has its bootstrap supply, gate resistors and dead-time resistor. Dead time: 100 ns on the PFC legs, 1 µs on the line leg, 200 ns on the inverter. Drivers are disabled by default (pull-up on DRV_DIS). |
| Sensing | Bus voltage and the two mains lines, each through a 4 MΩ / 16 kΩ divider. Heatsink NTC connector J6. |
| Bleeder | 2 × 75 kΩ. The bus falls below 60 V in about 9 minutes. This is written on the board notes as a hazard time. |
| Connectors | J3: bus out to the aux board. J4: 18 V and 5 V in from the aux board. J5: 26-way ribbon to the control board. |

**Checks:**
- The netlist from the schematic matches the design: 97 nets, 130 components.
- ERC: 0 errors.

**Fixes made along the way:**
- The UCC21520's floating supply pins first failed ERC with "power input not driven". The bootstrap and switch nodes now carry power flags, as on the aux board.
- The aux board's schematic and netlist scripts were made reusable: title, notes and paper size are settings. The aux schematic regenerates byte-identical.

## 3. Parts (`bom.py`, live Digi-Key search)

- **Coverage:** 43 purchasing lines covering 116 placed parts.
- **Result:** 37 lines meet every catalogued requirement. 6 are proposed but have a value the catalogue does not give.
- **Cost:** about ₹17,000 per board in bought parts at 5 boards. This leaves out the in-house magnetics, the heatsink and the fan.

**Main choices:**

| Position | Part |
|---|---|
| Q1–Q4 (PFC fast legs) | fastSiC FF07075E-3A |
| Q5/Q6, Q20/Q21 | Infineon IPW60R016CM8 |
| C10–C13 | Chemi-Con ESMR451VSN471MR40S (450 V, 470 µF, snap-in) |
| C20/C21 | KEMET R75RW32205030J (0.22 µF, polypropylene, 37.5 mm) |
| C30/C31 | TDK B32926C3685M000 (6.8 µF) |
| U1–U4 | TI UCC21520ADWR |
| U5/U6 | Allegro ACS724LLCTR-30AB |
| U7 | Allegro ACS732KLATR-40AB |
| K1 | G2RL-1-E-HA DC12 |
| F1 | Schurter 8020.5023.G |

**Substitutions after the first search** (8 lines had failed). For each: what was wrong, and what was done.

- **J1 mains terminal.** The search was tied to one Phoenix part number family that matched nothing in stock. Now Phoenix 1548129: same pin pitch, 17.5 A, 400 V (IEC).
- **CX1/CX2.**
  - The EMI model asks 1.3 µF per stage; no 1.3 µF part is stocked.
  - 1.5 µF lies inside the model's window (1.17–1.63 µF).
  - The stocked 275 V parts fail against 277 V mains. The Cornell Dubilier 155MKP275K is rated 310 V AC and 27.5 mm pitch.
  - Its footprint is now the 13 mm-wide one.
- **L1/L2 differential-mode chokes.** No 150 µH / 15 A choke is in stock anywhere in the search. They are now wound in-house, like L3 and L10/L11, on a 40 mm placeholder footprint.
- **R1/R2.** Every 115 kΩ 2512 in the search was out of stock. Now the E24 value 120 kΩ, which is inside the discharge window (109–121 kΩ).
- **C30/C31.** 6.8 µF film is made only at 37.5 mm pitch, so the footprint grew to 41.5 × 20 mm.
- **C20/C21.** The 37.5 mm resonant capacitor needs its own 41.5 × 15 mm footprint. The search now asks for ±5 % polypropylene at 1.25 kV and above. TDK B32656A7224J000 (2197 in stock) is listed as the alternative.
- **U1–U4.** The standard UCC21520DW had only 6 in stock. The A version has a lower supply cut-out. Two conditions are added:
  - its cut-out must be checked against each switch's lowest gate voltage;
  - the control board must hold PWM off until 18 V is up.
- **U5/U6.** The ±20 A sensor had no stock. The ±30 A version gives 66 mV/A, so 1.84–3.16 V over the PFC's ±10 A. It has the same pins.
- **U7.** The ACS733 is discontinued with no stock. The ACS732 has the same pins and the same 1 MHz bandwidth. Digi-Key also lists it as discontinued, but holds 1668. So:
  - The search tool can now accept a discontinued part on purpose (`accept_lifecycle`) for one position, with the reason recorded. Such a part shows as "to check", not "meets". A test covers this.
  - For production, U7 must be replaced by a current transformer or a sensor in active supply.
- **J5.** The first header had no stock. Now On Shore 302-S261, a shrouded 26-way header.

**Lines marked "unverified"** need a datasheet check before ordering. They are listed in `chosen-parts.json` under `to_check`:

| Position | Check on the datasheet |
|---|---|
| RV1 | surge current, pitch |
| RT1 | energy (108 J needed at switch-on) |
| R1/R2 | voltage rating |
| C30/C31, C20/C21 | ripple current at 27 kHz (9.7 A rms each for C20/C21) |
| U7 | lifecycle |

## 4. Placement on the study's outline (`place.py`)

- **Board:** 250 × 180 mm, from the study.
- **Edges:** mains inlet on the left, heatsink on the top edge, coil on the right.
- **Heatsink:** 150 × 40 mm, set 25 mm from the coil end. It is a keep-out: nothing is placed under it.
- **Switch row:** all eight TO-247 switches stand in one row, tab to the heatsink. From the mains end:
  1. the line-frequency leg;
  2. PFC phase A;
  3. PFC phase B;
  4. the inverter, nearest the coil.
- **Drivers:** each driver sits under its pair of switches, with its gate, bootstrap and dead-time parts packed beside it.

**The rest of the layout:**
- **Left column:** the EMI filter going up the board edge.
- **Middle:** the inrush relay and NTC, then the PFC inductors with their sensors.
- **Middle right:** the 2 × 2 bulk block.
- **Right:** the inverter's DC link and resonant pair next to the coil lugs.
- **Bottom:** the connectors to the other two boards.

**Checks:**
- 133 footprints (130 parts + 3 M4 mounting holes).
- 0 overlaps, 0 parts off the board, heatsink clear.
- The result repeats byte for byte.
- The top view is in `out/placement-top.png`.

The aux board's placement script was made reusable: its footprint libraries and mounting-hole type are settings. Its board regenerates byte-identical.

**Not done yet:**
- **Routing.** Most connections here are power: copper pours to be drawn and checked by hand, not auto-routed.
- **Clearance rules** for mains and 400 V.
- **DRC, Gerbers and a bring-up plan.**

## Open items (owners in brackets)

- **EMI:** the varistor clamp check still fails, and the X-capacitor discharge standard needs confirming (Aman).
- **Provisional capacitor choices:** no hold-up, the bulk at 1.41 mF and the split resonant capacitors at 1000 V (Aman, Vaidahi).
- **In-house magnetics:**
  - L1/L2, L3, L10 and L11 have no cores chosen yet;
  - their footprints are placeholders;
  - L3 is not sized by the EMI model yet.
- **U7 coil sensor:** check the PROGRAM pin and set the over-current trip divider (R36/R37).
- **U1–U4:** the A version's supply cut-out needs checking.
- **Resonant and DC-link capacitors:** ripple at 27 kHz, from their datasheets.
- **J1:** pins against the footprint, and the wire size for 12 A (a 2.5 mm² block would give margin).
- **Not chosen yet:** the fan (the study asks for 34 CFM) and the heatsink part.
- **The control board:** not started. Its connector J5 is fixed here.
