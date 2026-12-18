# Bring-up plan and results check for the auxiliary flyback, 18 December 2026

**For:** whoever brings up the first auxiliary boards (a named engineer for everything above 20 V), Aman (auxiliary supply)
**Files:**
- `bringup/aux-flyback/BRINGUP.md`: the document to work from
- `plan.py`, `results-template.csv`, `examples/`
- `bringup/tests/`

## Summary

Step 5 of the pipeline starts with the board that exists: the auxiliary flyback. A power-stage board will reuse the same pattern.

**The bring-up document is generated from the design.** It has 46 tests in 5 stages, each with an expected value, a pass window and the reason for it. The sources are:
- the workbench study;
- the component values;
- the transformer design;
- TI's UCC28C44 datasheet (SLUS458I, June 2024), read from its electrical-characteristics table for this step.

Change the design and the plan changes with it: `make.sh` now regenerates it.

**Measured results go back through the same model.** Engineers fill in one row per test. The check marks each test pass / warn / fail / recorded / missing and, more usefully, works out what the numbers mean for the design.

## The stages

| Stage | Setup | Main checks |
|---|---|---|
| 0 Unpowered | T1 on the LCR meter before fitting; board with a 4-wire ohmmeter | T1 Lp ±5 %, leakage, ratio, polarity, winding resistance. Board resistances that prove the parts are fitted the right way round: the primary reads 3.3 Ω between BUS_F and DRAIN only if T1 is oriented correctly |
| 1 Controller on a bench supply | 15 V into the VDD test point; bus not connected | Start and stop thresholds, VREF, oscillator (132 kHz expected with the fitted R5 13 kΩ and C5 1 nF), gate frequency and maximum duty, current-limit trip injected at CS. Nothing above 20 V |
| 2 Low bus, 150 V | Isolated, current-limited DC supply | Start-up time, output at no load and full load, peak current at CS, clamp voltage, ripple, efficiency, overload point, short circuit. At 150 V the duty at full load is 0.37, so the whole converter is exercised at a third of the final voltage |
| 3 Full bus | 242 V (the bus before the PFC runs), then 300, 400 and 450 V | Start-up before the PFC, switch peak voltage (warn above the 675 V design, fail above 80 % of the switch rating), output, efficiency, clamp, short circuit, load step |
| 4 Heat | 1 h at 450 V, full load | T1 rise (expected 13 K, fail above 40 K); Q1, D2, the clamp resistor, RF1 and C11 recorded |

The document starts with safety:
- every node is at mains potential once the board is fed from the bus;
- use an isolated supply and HV differential probes;
- C1 discharges with τ = 3.1 s through the start-up chain, so wait 16 s and measure J1 below 50 V before touching.

## What the check feeds back

| Measured | Worked out | Proposed change |
|---|---|---|
| T1 inductance | AL, then the gap from TDK's AL–gap relation for this core | `t1.gap_mm`: change the gap, never the turns. It also re-checks the flux at the current limit |
| Clamp voltage (or bench leakage) | Leakage in circuit, from the RCD-clamp energy balance | `study.p.llkPct`; new R13/R14 for the 225 V clamp |
| Oscillator frequency | This controller's RT/CT constant | `design.R5` (E96) |
| Output voltage | The FB voltage this controller regulates at | `design.R6` (E96) |
| Current-limit trip | The limit current and the flux in T1 at it | A warning if it leaves the 80 % margin |
| Efficiency | | `study.p.eta`. Below the 70 % the transformer was sized with, rerun the workbench, `t1.py` and `design.py` |
| T1 temperature rise | The loss T1 really has (the model's heat formula, inverted) | A note if it exceeds the model by 50 %. Look first at the core-loss exponents, which are assumed |
| Start-up time | Current the controller drew before starting | A note against the datasheet's 100 µA |

The expected efficiency, 81.8 %, comes from the loss model: switch, diode and clamp losses from the workbench, plus T1's losses from `t1.py`. The pass limit is the 70 % the design assumed, with a warning more than 5 points below the model.

## Checks run

- 12 tests (`bringup/tests/`):
  - a board measuring exactly as modelled passes with no part changes;
  - every window contains its expected value;
  - the datasheet limits are in the right order;
  - the template lists every test.
- The inverse calculations are tested: the suggested gap is TDK's own 0.50 mm for 103 nH, the new R5 and R6 hit 130 kHz and 18.0 V, and the resized clamp brings the clamp back to 225 V.
- A worked example with **invented values** (`examples/`) shows a real report:
  - one fail (Lp 2.31 mH, under 95 %) and one warn (leakage);
  - the suggestions: a 0.50 mm gap (it reads as 0.54 mm), R5 12.1 kΩ and R6 60.4 kΩ;
  - the leakage in circuit worked out from the clamp voltage.

## Open

- The power-stage board (EMI, PFC, half-bridge, gate drive, resonant capacitor), with its own bring-up in the same pattern.
- The check proposes changes but does not apply them: an engineer decides. Applying them automatically, behind a review, is a later step.
- The thermal tests for Q1, D2, the clamp resistor, RF1 and C11 are record-only until those parts' losses are modelled and their part numbers chosen.
