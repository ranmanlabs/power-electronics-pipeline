# Bring-up results: auxiliary flyback, EXAMPLE-invented-values.csv

Checked by `bringup/aux-flyback/plan.py check` against the design files. fail 1, missing 18, pass 26, warn 1.


## Stage 0 Unpowered

| Test | Measured | Expected | Window | Result |
|---|---|---|---|---|
| `t1.Lp` T1 primary inductance | 2.31 mH | 2.442 | 2.32 – 2.565 mH | **FAIL** |
| `t1.Llk` T1 leakage inductance | 31 µH | 26.59 |  – 48.85 µH | **warn** |
| `t1.ratio` T1 turns ratio | 8.09  | 8.105 | 7.943 – 8.267  | pass |
| `t1.polarity` T1 polarity | ok  |  | ok  | pass |
| `t1.Rp` T1 primary resistance at 20 °C | 3.4 Ω | 3.313 | 2.816 – 3.809 Ω | pass |
| `board.visual` Board visual check | ok  |  | ok  | pass |
| `r.RF1` Fusible resistor RF1 | 10.1 Ω | 10 | 9 – 11 Ω | pass |
| `r.primary` T1 primary in circuit | 3.45 Ω | 3.313 | 2.65 – 3.975 Ω | pass |
| `r.clamp` Clamp resistors R13 + R14 | 71.6 kΩ | 72 | 68.4 – 75.6 kΩ | pass |
| `r.gate` Gate pull-down | 10.05 kΩ | 10 | 9.502 – 10.5 kΩ | pass |
| `r.out` Output load and divider | 2.13 kΩ | 2.135 | 2.028 – 2.242 kΩ | pass |
| `r.bus` No short across the bus | 640 kΩ |  | 100 –  kΩ | pass |

## Stage 1 Controller on a bench supply

| Test | Measured | Expected | Window | Result |
|---|---|---|---|---|
| `ctl.vdd_on` Start threshold | 14.3 V | 14.5 | 13.5 – 15.5 V | pass |
| `ctl.vref` VREF | 5.02 V | 5 | 4.9 – 5.1 V | pass |
| `ctl.f_osc` Oscillator frequency | 121.5 kHz | 132.3 | 119.8 – 144.2 kHz | pass |
| `ctl.f_sw` Gate frequency | 60.7 kHz | 66.15 | 59.88 – 72.08 kHz | pass |
| `ctl.dmax` Maximum duty | 47.6 % | 48 | 46 – 50 % | pass |
| `ctl.vgate` Gate high level | 14.9 V | 15 | 13.5 – 15.2 V | pass |
| `ctl.idd` Supply current while switching | 4.1 mA |  |  – 6 mA | pass |
| `ctl.cs_trip` Current-limit threshold | 0.98 V | 1 | 0.9 – 1.1 V | pass |
| `ctl.vdd_off` Stop threshold | 9.1 V | 9 | 8 – 10 V | pass |

## Stage 2 Low bus, 150 V

| Test | Measured | Expected | Window | Result |
|---|---|---|---|---|
| `lv.t_start` Start-up time at 150 V | 2.3 s | 2.054 | 0.9191 – 4.731 s | pass |
| `lv.vout_nl` Output, no load | 18.31 V | 18 | 17.34 – 18.68 V | pass |
| `lv.vout_fl` Output, full load | 18.27 V | 18 | 17.34 – 18.68 V | pass |
| `lv.cs_pk` Peak current-sense voltage, full load | 0.66 V | 0.6295 | 0.535 – 0.7239 V | pass |
| `lv.vclamp` Clamp voltage, full load | 214 V | 192 | 152.4 – 227.7 V | pass |
| `lv.ripple` Output ripple, full load | 62 mV |  |  – 100 mV | pass |
| `lv.eff` Efficiency, full load | 78.5 % | 81.76 | 70 –  % | pass |
| `lv.iout_max` Overload point |   | 1.13 | 0.485 – 1.57 A | missing |
| `lv.short` Output short circuit, 10 s |   |  | ok  | missing |

## Stage 3 Full bus

| Test | Measured | Expected | Window | Result |
|---|---|---|---|---|
| `hv.t_start` Start-up time at 242 V (bus before the PFC runs) |   | 1.083 |  – 2.021 s | missing |
| `hv.vds_pk` Switch peak voltage, 450 V, full load |   | 642 |  – 960 V | missing |
| `hv.vout_300` Output at 300 V, full load |   | 18 | 17.34 – 18.68 V | missing |
| `hv.vout_400` Output at 400 V, full load |   | 18 | 17.34 – 18.68 V | missing |
| `hv.vout_450` Output at 450 V, full load |   | 18 | 17.34 – 18.68 V | missing |
| `hv.eff_400` Efficiency at 400 V, full load |   | 81.76 | 70 –  % | missing |
| `hv.ripple_450` Output ripple at 450 V, full load |   |  |  – 100 mV | missing |
| `hv.vclamp_450` Clamp voltage at 450 V, full load |   | 192 | 152.4 – 227.7 V | missing |
| `hv.short` Output short at 450 V, 10 s |   |  | ok  | missing |
| `hv.step` Load step 10 % → 100 % |   |  |  – 0.9 V | missing |

## Stage 4 Heat, 1 hour at 450 V full load

| Test | Measured | Expected | Window | Result |
|---|---|---|---|---|
| `th.t1_rise` T1 temperature rise |   | 12.59 |  – 40 K | missing |
| `th.Q1` Q1 switch case temperature |   |  |   | missing |
| `th.D2` D2 output diode temperature |   |  |   | missing |
| `th.R13` R13 clamp resistor temperature |   |  |   | missing |
| `th.RF1` RF1 fusible resistor temperature |   |  |   | missing |
| `th.C11` C11 output capacitor temperature |   |  |   | missing |

## What the results say about the design

- T1 Lp 2.31 mH: AL 97 nH means a gap of about 0.54 mm (TDK K1/K2); 103 nH needs 0.50 mm. Change the gap, not the turns.
- Clamp at 214 V with 0.367 A peak means 42 µH effective leakage in circuit (bench: 31 µH).
- Oscillator 121.5 kHz: this board's constant is 1.580 (design 1.72). For 130 kHz use R5 12.1 kΩ (E96).
- Output 18.31 V means FB regulates at 2.543 V: for 18.0 V use R6 60.4 kΩ (E96).
- Current limit on this controller 0.980 V → 0.557 A at 450 V: 260 mT in T1.
- Start-up 2.3 s at 150 V: 139 µA charges C3 of the 205 µA the chain gives, so the controller drew about 67 µA before starting (datasheet up to 100 µA).

Proposed changes (also in the `.feedback.json` file): `t1.gap_mm` → 0.498, `study.p.llkPct` → 1.72, `design.R5` → 12.1kΩ, `design.k_osc` → 1.58, `design.R6` → 60.4kΩ, `study.p.eta` → 0.785. Apply them in the study or design files and rerun `hardware/kicad/aux-flyback/make.sh`; an engineer decides.
