# Auxiliary flyback: real parts for every position, and a safer input connector, 18 December 2026

**For:** whoever approves the auxiliary board's parts and orders the first boards, Aman (auxiliary supply)
**Files:**
- `hardware/kicad/aux-flyback/bom.py` and `chosen-parts.json`
- `gen_fp.py` (J1 footprint) and `place.py`
- `parts/partsel/`
- `bringup/aux-flyback/plan.py`

## Summary

Every part on the auxiliary board now has a proposed real part:
- manufacturer, part number, Digi-Key number and datasheet;
- from a live Digi-Key India search;
- each checked against its value, its ratings and the footprint it has to fit.

All 36 lines are in stock for 5 boards and sold as cut tape or singly. Parts cost **₹2,092 per board**, plus **₹549 for T1's core halves, former and clips**: ₹2,640 at 5 boards, before freight and duty. The fabrication BOM (`out/fab/aux-flyback-bom.csv`) carries the part numbers, and every line has an empty "Approved by" column.

Checking the picks against the board turned up four problems. They are fixed here:

| Problem | What was wrong | Fix |
|---|---|---|
| **J1 was rated 300 V on a 450 V bus** | The Metz terminal block its footprint was drawn for is listed at 300 V, and has no stock. So is every 7.5 mm screw block with a KiCad footprint | Würth 691404910002B, UL 600 V AC, 30 A, spring clamp. New footprint drawn from Würth's drawing; J1, RF1, C1, C2 and R11 moved |
| Parts didn't fit the board | The parts search checked ratings only. For the aux parts it proposed a TO-220 switch for a TO-247 footprint, a SOD-123FL diode for SMB, and 8 mm capacitors for 10 mm | The search now checks package, can size, lead spacing and body size against the footprint |
| Controller unavailable | UCC28C44D is obsolete; UCC28C44DR has no stock | UCC28C44QDRQ1: same die and pinout, −40 to 125 °C. The commercial UCC38C44 (70 °C junction) was rejected |
| Bring-up limit too loose | The switch-voltage test failed only above 960 V, which assumed a 1200 V part | The limit follows the part fitted: STW6N90K5, 900 V, so it now fails above **720 V** (80 %) |

## How a part is chosen

`bom.py req` writes one requirement per position (or group of identical positions) from `design.json`, the study and T1. Each requirement has:
- **Value:** exact, to ±0.1 %. An earlier ±0.5 % window let 22.1 kΩ stand in for 22 kΩ.
- **Ratings:**
  - voltage from the net's working voltage with 80 % derating;
  - power from the design;
  - tolerance where the circuit needs it (1 % on the divider, the oscillator and the sense resistor);
  - dielectric: C0G for timing and filters, X7R for decoupling;
  - reverse recovery for the clamp diode;
  - ESR and ripple current for the output capacitors.
- **Fit:** what the footprint accepts.
  - chip size (0805, 1206, 2512);
  - SOD-123 but not SOD-123F; SMA or SMB;
  - TO-247-3 but not TO-247-4;
  - SOIC-8, 3.9 mm;
  - can diameter, lead spacing, film body size;
  - axial body length.
- **A part number** where only one part fits: U1, J1, J2, and T1's TDK parts.
- **Checks the catalogue can't make**, listed against the line for the approver. For example: the resistor working voltage, and that RF1 opens safely at 450 V DC.

**Ranking.** The tool ranks candidates in this order:
1. Meets every requirement.
2. In stock for the build.
3. Sold in small quantities: a full reel ranks last. Before this fix, a third of the picks were reel-only.
4. Price.

**Q1 is silicon only.** The controller drives the gate from VDD (about 14 V), and SiC MOSFETs are specified at 15 to 18 V.

**Approval.** `bom.py apply` writes `chosen-parts.json`. `design.py` puts the chosen parts on the schematic, and from there they reach the board and the BOM. Once an engineer fills in `approved_by`, a later search can't silently replace that part; it only notes a newer proposal beside it.

## The parts

| Position | Part | Note |
|---|---|---|
| J1 | Würth 691404910002B | 600 V; footprint to check against a sample, below |
| RF1 | Yageo FKN1WSJR-52-10R | fusible wirewound 1 W |
| C1 | CDE 475CKE450MLN | 4.7 µF 450 V, 10 mm. Lowest stock on the board: 86 |
| C2 | Eaton EFX2S30K104B012LH | 100 nF 630 V DC polypropylene, 15 mm pitch |
| U1 | TI UCC28C44QDRQ1 | automotive grade of the designed part |
| Q1 | ST STW6N90K5 | 900 V, 1.1 Ω, TO-247. Peak drain 642 V expected, 675 V design |
| D1 | Nexperia US1MJ | 1000 V, 1 A, 75 ns, SMA |
| D2 | Diotec SK210 | 100 V, 2 A Schottky, SMB |
| C11, C12 | Panasonic EEH-AZK1E471B | 470 µF 25 V hybrid polymer, 20 mΩ, 2.8 A ripple each |
| T1 | TDK B66311G0500X187 + B66311G0000X187, former B66206B1110T001, 2 × clip B66206A2010X000 | wound in-house; wire is not in the BOM |

The rest are standard chip resistors and capacitors from Vishay, KOA, Yageo, Stackpole, Samsung, Würth, KEMET and Walsin. The full list, with the candidates considered for each position and why the others were rejected, is `parts/out/aux-flyback.selection.md`.

## The new J1 footprint

Würth's drawing (691 404 910 0xxB, rev A) shows:
- **Pins:** two per pole, in line front to back, 12.5 mm apart; pins 1.5 × 1.2 mm in Ø2.0 mm holes; pole pitch 7.5 mm.
- **Body:** 16.2 × 22.8 mm.

The footprint gives each pole two pads with the same number, so both pins carry the current.

**Check against a sample before ordering boards.** The drawing's "PCB layout" view is not to scale and seems to show the rear pin offset sideways. The front and side views, which agree with each other, show the pins in line, and the footprint follows those.

J1 now sits at the left edge with the wire entry facing out. Placement, routing and DRC are clean again. Pole to pole the copper is 4.3 mm apart, against the 2.5 mm needed at 450 V.

## Still to check (listed per line in the BOM)

- **J1:** the footprint against a sample, as above.
- **RF1:** its fusing behaviour at 450 V DC.
- **R1–R3, R13, R14:** working voltage, 188 V and 141 V. 1206 and 2512 thick-film parts are usually rated 200 V and 500 V.
- **U1:** the Q1 part's datasheet limits against SLUS458I, which the bring-up windows use.
- **Q1:** gate charge and threshold at a 14 V drive.
- **D2:** forward drop at the 3.1 A secondary peak.

## Also changed

- **Parts tool:**
  - reads sizes in mm, reverse-recovery times and Digi-Key's "500MW" (meaning 500 mW, not megawatts);
  - new categories: zener, ceramic capacitor, connector, IC, magnetics part;
  - two new kinds of check: text patterns, and an exact part number.
- **The 2 kW study's BOM:** regenerated from the cache with the corrected tool. Its aux lines (Q40, D40, C40) are study-level guesses with no footprint: the board BOM above replaces them.
