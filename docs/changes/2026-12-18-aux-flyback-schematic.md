# Auxiliary flyback schematic, 18 December 2026

**For:** Aman (system, auxiliary supply), Vaidahi (the supply feeds the inverter's gate drive and control), the reviewer who signs off the schematic
**Files:** `hardware/kicad/aux-flyback/` (PDF for review: `aux-flyback.pdf`)

## Summary

This is the first KiCad schematic: the auxiliary flyback that makes 18 V from the DC link for control, gate drive and fans. It is **generated** from the workbench study. Every value is calculated from the study or from a stated rule, and the reason is stored with the part (in `design.json` and in each symbol's "Basis" field).

Checks run:
- KiCad's electrical rules check reports **no errors**.
- KiCad's exported netlist matches the intended connections **net for net** (21 nets, 42 parts).

It is a **draft for review**. Nothing here is approved until an engineer signs it off.

## Circuit decisions (confirmed 18 December)

- **Non-isolated:** the 18 V output is referenced to the bus negative. This is usual in induction cookers, where the gate drivers and controller sit at bus potential. **Every node on this board is at mains potential**, so layout must use mains clearances and nothing on it may be touchable.
- **Discrete current-mode controller:** TI UCC28C44 (datasheet SLUS458I, June 2024) driving the external high-voltage MOSFET the workbench sized. It switches at 65 kHz with a 48% maximum duty, and its output runs at half the oscillator frequency.
- **Regulation from the output itself:** a divider from 18 V into FB. Because the output shares the controller's ground, no optocoupler or auxiliary winding is needed.
- **Supplying the controller:** a resistor chain from the bus starts it, then it runs from the 18 V output through 220 Ω and a 15 V zener. The zener is there because the datasheet gives an absolute maximum of 20 V and a recommended maximum of 18 V.

## Values and their basis (main ones)

| Part | Value | Why |
|---|---|---|
| R1–R3 start-up | 3 × 220 kΩ, 1206 | 0.34 mA at the 242 V pre-PFC bus, above the 100 µA maximum start-up current; 150 V and 100 mW each at 450 V |
| C3 VDD | 22 µF | reaches the 14.5 V start threshold in about 1.3 s, and carries the controller for 16 ms while the output rises |
| R5, C5 oscillator | 13 kΩ, 1 nF | 130 kHz oscillator for 65 kHz switching. The datasheet gives curves, not a formula; f ≈ 1.72/(RT·CT) matches its example (15.4 kΩ, 1 nF, 110 kHz). **Measure and trim at bring-up.** |
| R6, R7 feedback | 62 kΩ / 10 kΩ | 2.5 V × (1 + 6.2) = 18.0 V |
| R8, C7, C8 compensation | 22 kΩ, 22 nF, 1 nF | starting values only; **tune with a loop analyser** |
| R11 current sense | 1.8 Ω | limit 0.9 V (minimum threshold) / 1.8 Ω = 0.50 A, 1.32 × the 0.378 A peak the design needs |
| R12, C9 sense filter | 1 kΩ, 470 pF | 0.47 µs filter against a 2.1 µs minimum on-time (the datasheet lists no leading-edge blanking) |
| R13, R14, C10, D1 clamp | 2 × 36 kΩ, 2.2 nF, 1000 V ultrafast diode | 49 µH leakage (2% of Lp) gives 0.68 W at a 225 V clamp. R = Vcl²/P = 74 kΩ; C keeps the ripple under 10%. The diode blocks 675 V |
| Q1 | ≥ 844 V MOSFET, TO-247 | from parts selection (role aux.sw); TO-247 for creepage at 675 V |
| T1 | Lp 2.44 mH, Np/Ns 7.98 | workbench result; core and winding from OpenMagnetics |
| D2 | ≥ 93 V Schottky | 74 V reverse, 0.44 A average, 3.0 A peak |
| C11, C12 | 2 × 470 µF, 25 V low ESR | 503 µF needed; bank ESR ≤ 30 mΩ; 0.94 A rms |

The part numbers for Q1, D2, C11/C12 and the passives come from the parts-selection step (roles aux.sw, aux.d, aux.cout). The schematic carries the role so the two stay linked.

## Found while drawing it

1. **The flyback must start before the PFC runs.** At that point the bus is only about 242 V (180 V mains, rectified), but the workbench sizes the flyback from 300 V. In DCM the peak current is unchanged and the duty rises to about 0.25, well within the controller's 48%, so it does start. Even so, the workbench's input range for this block should be widened to cover it. **Action:** Aman.
2. **The transformer symbol has no polarity dots.** The schematic note fixes the polarity by pin number:
   - winding starts are pin 1 (primary, at the bus) and pin 4 (secondary, at bus negative);
   - pin 3 goes to the rectifier anode.

   The winding specification must use the same numbering.
3. **No transformer footprint yet:** it follows from the core OpenMagnetics chooses.

## Not done yet

- **PCB layout** (the next part of step 4): placement, the primary switching loop (C2, T1, Q1, R11) kept tight, mains clearances, then routing and Gerbers.
- **Installing KiCad on this Mac:** the KiCad 10.0.9 install is waiting for the Mac password. Until it completes, KiCad's command-line tool ran from the downloaded package, checksum verified against Homebrew's. Because KiCad isn't installed yet, the rules check also warns that the standard libraries are not registered; those warnings go away once it is.
- **Review and sign-off** of the schematic by an engineer.
