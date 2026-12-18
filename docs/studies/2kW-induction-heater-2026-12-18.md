# Power Electronics System Workbench

Describe an application and the workbench configures its sub-systems, checks each one, and rolls the results up with what has to change to pass. Models marked Draft are unvalidated; template values and estimates are proposals, not measurements.

Copy this text to keep the study.

No rail currents entered yet for the 2 kW induction heater: the auxiliary supply is sized on a 6.11 W placeholder. Vaidahi needs to enter the loads under Auxiliary supply, Loads.

Output power **2000 W**

Power at the DC link **2105 W**

Overall efficiency **93.36%**

Sections passing **4 of 5**

System design check: 1 open

Work one application at a time, in the order shown: everything is checked for the application selected here only, never across applications. Describe it with its input and outputs. The workbench configures the sub-systems that the application needs, draws them as a block diagram, and rolls every block's checks up into pass, check or fail, each with what has to change to reach pass. Template values are proposals to confirm, not data.

### Application

Application

### Input

Mains minimum *V rms* Mains maximum *V rms* Line frequency *Hz*

### Outputs

| Name | Defined by | Voltage | Current | Power |  |
| --- | --- | --- | --- | --- | --- |
|  |  |  |  | *W* |  |

### Targets and assumptions

Overall efficiency target (placeholder) *(0 to 1)* Hold-up time *ms* Ambient *°C* DC link nominal *V* DC link minimum *V* DC link maximum *V* Input filter efficiency (placeholder) *(0 to 1)* PFC efficiency (placeholder) *(0 to 1)* Power stage efficiency (placeholder) *(0 to 1)* Conducted EMC target

### Configured system

Colour is the block's status (green pass, amber check, red fail), and the label says so in words. Select a block to open its section. Dashed arrow: power taken for the auxiliary supply.

- Frequency control reaches the lowest requested power (110.9 W at the highest frequency and bus).
- The stage can reach the highest requested power (4225 W available at low bus).
- Timer resolution gives power steps of at most 0.164%.
- Setpoint noise stays inside the hysteresis band.
- Resistance read from current and phase separates accepted from rejected utensils by a factor of 1.84. Current alone does not: the probe at 30 kHz reads 5.09 to 6.17 A for accepted and 5.67 to 9.72 A for rejected, so the phase must be measured too. (Assumed utensil data.)
- A 10% error in the resistance needs the current-to-voltage timing known to 123 ns at the weakest accepted vessel; one timer count is 10 ns.
- If the vessel is lifted at the full-power frequency (27 kHz), the coil current rises to 34.1 A peak, 1.24 times the normal 27.5 A, until the controller reacts.
- Overall efficiency 93.36% against a target of 85%.
- All 23 reference checks pass.

### What has to change to reach pass

1. check The transformer has not been cross-checked with OpenMagnetics.

   **To reach pass:** Export the job on the hand-off tab, run om_runner.py, and load the result file.

### Where the losses are

| Block | Loss | Share |
| --- | --- | --- |
| EMI filter, surge and inrush | 4.93 W | 3.67% |
| Totem-pole PFC | 32.1 W | 23.9% |
| Half-bridge series-resonant inverter | 93.9 W | 69.9% |
| Auxiliary supply | 3.4 W | 2.53% |

Losses use each block's efficiency, which is an estimate for every block without a model.

## EMI filter, surge and inrush

pass Draft model status

2 x (155 µH, 1.3 µF), corner 11.2 kHz; differential-mode margin 8.54 dB

### Derived from the system and the PFC

| Mains | 180 to 277 | V rms, 50 Hz |
| --- | --- | --- |
| Line current at the lowest mains | 12 | A rms |
| PFC switching frequency | 65 | kHz |
| PFC input ripple (phases added) | 5.94 | A pk-pk |
| Bulk capacitor | 4.3 | mF |
| Conducted-emission class | Class B | (average limit used) |

### Differential-mode filter (each stage is one inductor and one X capacitor)

Stages Inductance per stage *µH* X capacitance per stage *µF* Cancellation credited from interleaving *dB* Margin required *dB* Choke resistance, total (placeholder) *mΩ*

### Safety

Y capacitance to earth, total *nF* Leakage limit (confirm the standard) *mA* X discharge resistor *kΩ* Discharge time (confirm the standard) *s* Supply rating *A*

### Inrush and surge

Limiter resistance, cold *Ω* Limiter resistance, hot *Ω* Inrush peak limit *A* Limiter energy rating *J* Bypass relay power *W* Varistor continuous rating *V ac* Surge level, line to line *kV* Varistor surge-current rating *A* Varistor clamp voltage *V* Voltage rating of parts behind it *V* Bypass relay across the limiter

### Result

| Filter corner | 11.2 kHz | 2 stage(s) |
| --- | --- | --- |
| Earth leakage | 0.461 | mA |
| Largest X discharge resistor | 2.05 MΩ |  |
| Inrush peak | 32.6 | A |
| Energy into the limiter per start | 330 | J |
| Filter, limiter and discharge loss | 4.93 | W |

### Differential-mode noise against the limit

| Harmonic | Frequency | Noise | Limit | Attenuation needed | Filter gives | Spare |
| --- | --- | --- | --- | --- | --- | --- |
| 3 | 195 kHz | 140 dBµV | 53.8 dBµV | 90.7 dB | 99.2 dB | 8.54 dB |
| 4 | 260 kHz | 135 dBµV | 51.4 dBµV | 88.1 dB | 109 dB | 21.1 dB |
| 5 | 325 kHz | 131 dBµV | 49.6 dBµV | 86.1 dB | 117 dB | 30.9 dB |
| 6 | 390 kHz | 127 dBµV | 48.1 dBµV | 84.4 dB | 123 dB | 38.9 dB |
| 7 | 455 kHz | 125 dBµV | 46.8 dBµV | 83 dB | 129 dB | 45.7 dB |
| 8 | 520 kHz | 122 dBµV | 46 dBµV | 81.5 dB | 133 dB | 51.8 dB |
| 9 | 585 kHz | 120 dBµV | 46 dBµV | 79.4 dB | 137 dB | 58 dB |
| 10 | 650 kHz | 119 dBµV | 46 dBµV | 77.6 dB | 141 dB | 63.5 dB |

Noise is the harmonic of the PFC ripple through a 50 Ω measuring network, compared with the average limit (the stricter of the two for narrow-band noise). The required attenuation includes the margin set above.

### Checks

- Differential-mode filter: attenuation 99.2 dB at the first in-band harmonic (195 kHz) against 90.7 dB needed including 5 dB margin; worst harmonic has 8.54 dB spare.
- Common-mode noise is not predicted, and filter parasitics that limit attenuation above about 1 MHz are not modelled.

  **To reach pass:** Run a pre-compliance conducted-emissions scan on the first prototype and size the common-mode choke and Y capacitors from it.
- Earth leakage 0.461 mA at the highest mains with 5.3 nF of Y capacitance, against 5 mA.
- X-capacitor discharge: 2.6 µF total needs a discharge resistance of at most 2.05 MΩ to fall below 60 V in 10 s (230 kΩ entered).
- Inrush peak 32.6 A (peak mains over the 12 Ω cold limiter) against a limit of 55 A; charging the 4.3 mF bulk capacitor puts 330 J into the limiter.
- Limiter energy per start 330 J against a rating of 500 J (derated to 70%).
- Varistor surge rating 1000 A against 500 A.
- Varistor continuous rating 320 V ac against 318.5 V needed (115% of the highest mains).
- Clamp voltage 420 V against 80% of the 650 V downstream rating.
- Line current 12 A at the lowest mains against 80% of a 25 A supply (20 A).

### To reach pass

1. check Common-mode noise is not predicted, and filter parasitics that limit attenuation above about 1 MHz are not modelled.

   **To reach pass:** Run a pre-compliance conducted-emissions scan on the first prototype and size the common-mode choke and Y capacitors from it.

Draft model. The worst case assumes the interleaved phases add with no cancellation, so it is conservative for the fundamental. Common-mode noise, parasitic limits on attenuation, real measuring-network impedance and the saturation of the filter inductors are not modelled: a pre-compliance scan on the first prototype is what closes this block.

## Totem-pole PFC

pass Draft model status

L 518 µH per phase x 2, bulk 4.3 mF, 2105 W to the link

### Derived from the system

| Power at the DC link | 2105 | W (stage 2094 W plus auxiliary 11.3 W) |
| --- | --- | --- |
| Mains | 180 to 277 | V rms, 50 Hz |
| Bus | 400 | V |
| Hold-up | 20 | ms |
| Efficiency used | 0.985 | (placeholder from the system tab) |

### Design choices

Switching frequency *kHz* Interleaved phases Ripple ratio at low line, full load*% of peak* Bulk capacitance *mF* Capacitor tolerance *-%* Bulk ripple target *V pk-pk* Lowest bus voltage the load accepts *V* Switch voltage rating *V* Derating limit*%* Bus overshoot*%*

### Result

| Input power | 2137 | W |
| --- | --- | --- |
| Line current at low line | 12 | A rms (17 A peak) |
| Peak per phase | 8.48 | A |
| Inductance per phase | 518 µH | ripple 2.97 A pk-pk |
| Inductor peak current | 9.97 | A |
| Inductor rms current (no ripple term) | 6 | A |
| Capacitance for ripple target | 850 µF |  |
| Capacitance for hold-up (ideal) | 1.13 mF |  |
| Bulk ripple | 3.96 V | at -20%: 4.94 V |
| Switch voltage | 420 | V |

### Checks

- Bus (400 V) is above the mains peak (391.7 V at maximum).
- Bulk ripple 3.96 V pk-pk, 4.94 V with capacitance 20% low, against a 20 V target.
- Hold-up for 20 ms to 290 V needs 1.13 mF (ideal energy formula; the 3.44 mF available at -20% is enough).
- Switch voltage 420 V (bus plus 5% overshoot) against a 520 V derated limit.

### To reach pass

Nothing outstanding: every check in this section passes.

Draft model: continuous-conduction sizing. Zero-crossing behaviour, switching and conduction loss, and the EMI the stage produces are not modelled. The hold-up figure uses the ideal energy formula; the factor needed to match the Infineon reference is still unresolved.

## Half-bridge series-resonant inverter

pass Draft model status

Tuned 21.7 kHz, Q 3.1, runs at 27 kHz; efficiency to the workpiece 95.5%

### Derived from the system

| Power into the workpiece | 2000 | W (from the system outputs) |
| --- | --- | --- |
| Bus | 400 | V nominal, ±5% |

### Coil and workpiece (placeholders until measured)

Coil inductance with workpiece *µH* Resistance reflected by the workpiece *Ω* Coil winding resistance *Ω* Resonant capacitor *µF* Capacitor tolerance *±%*

### Operating limits and devices

Bus variation (ripple and regulation) *±%* Lowest frequency / highest tuned frequency Highest allowed frequency *kHz* Dead time *ns* Device output charge (placeholder) *nC* Turn-off fall time (placeholder) *ns* Rds(on) hot (placeholder) *Ω* Capacitor ESR (placeholder) *mΩ* Switch voltage rating *V* Switch overshoot*%* Derating limit*%* Switch current rating *A* Capacitor voltage rating *V* Capacitor rms current rating *A* Coil insulation limit *V*

### Tank

| Tuned frequency | 21.7 kHz | range 21.2 kHz to 22.3 kHz with capacitor tolerance |
| --- | --- | --- |
| Loaded quality factor | 3.1 |  |
| Lowest allowed frequency | 23.4 kHz |  |

### Operating points at the target power

| Bus | Frequency | Peak current | Switch current at turn-off | Capacitor peak voltage | Coil peak voltage | Power from the bus |
| --- | --- | --- | --- | --- | --- | --- |
| low bus 380 V | 26.5 kHz | 27.5 A | 21.5 A | 383 V | 572 V | 2093 W |
| nominal bus 400 V | 27 kHz | 27.5 A | 22.1 A | 377 V | 582 V | 2094 W |
| high bus 420 V | 27.4 kHz | 27.5 A | 22.7 A | 371 V | 592 V | 2095 W |

### Where the power goes (nominal bus)

| Workpiece | 2000 | W |
| --- | --- | --- |
| Coil winding | 75.5 | W |
| Switch conduction | 7.55 | W |
| Switch turn-off | 7.16 | W |
| Capacitor | 3.77 | W |
| Total from the bus | 2094 | W |

### Checks

- Power available at the lowest operating frequency (23.4 kHz, above the tuned frequency with capacitor tolerance) and low bus is 4225 W against 2000 W needed.
- Operating frequency from 26.5 kHz (low bus) to 27.4 kHz (high bus), against the allowed 23.4 kHz to 60 kHz.
- Switching current at turn-off is at least 21.5 A; zero-voltage turn-on needs 1 A for the 100 nC output charge in 200 ns (margin 21.5x).
- Switch voltage 462 V (high bus plus 10% overshoot) against a 520 V derated limit.
- Switch peak current: 27.47 A against a derated limit of 40 A.
- Resonant capacitor peak voltage: 383.4 V against a derated limit of 520 V.
- Resonant capacitor rms current: 19.43 A against a derated limit of 24 A.
- Coil peak voltage: 591.5 V against a derated limit of 800 V.
- Efficiency 95.51% (workpiece power over link power) comes from a model with a fixed load and placeholder device values. A time-domain check of the ideal circuit gave 12% more turn-off current than this model, so turn-off loss is probably understated.

  **To reach pass:** Measure the coil and workpiece (L, R at the working frequency), then replace the placeholders.

### To reach pass

1. check Efficiency 95.51% (workpiece power over link power) comes from a model with a fixed load and placeholder device values. A time-domain check of the ideal circuit gave 12% more turn-off current than this model, so turn-off loss is probably understated.

   **To reach pass:** Measure the coil and workpiece (L, R at the working frequency), then replace the placeholders.

Draft model: the bridge is represented by its fundamental and the load by one fixed resistance. Harmonics, the change of coil and workpiece with temperature, gate-drive loss and layout parasitics are not modelled. Replace the coil values with an LCR measurement of the real coil with the workpiece in place.

## Auxiliary supply

check Draft model status

Flyback from the 400 V link: Lp 2.44 mH, peak 0.378 A, 7.94 W

### To reach pass

1. check The transformer has not been cross-checked with OpenMagnetics.

   **To reach pass:** Export the job on the hand-off tab, run om_runner.py, and load the result file.

Rail currents in mA for the selected application only. The grey line under each box is the typical range for similar boards (hover for the reasoning): **engineering estimates, not measurements**, to catch order-of-magnitude slips. Nothing is pre-filled: until at least one load is entered the whole supply is sized on the 30 W placeholder from the requirements document.

| Rail | 2 kW induction heater Vaidahi | Regulator |
| --- | --- | --- |
| +18 V gate-drive bus | *mA*  typically 30 to 100 mA | flyback output |
| +12 V | *mA*  typically 200 to 1000 mA |  |
| +5 V | *mA*  typically 50 to 150 mA |  |
| +3.3 V logic | *mA*  typically 50 to 150 mA |  |

Placeholder power *W* Margin*%* Buck efficiency *(0 to 1)*

### Envelope (largest load on each rail across the applications)

| Rail | Current | Set by | Output power | Drawn from 18 V rail |
| --- | --- | --- | --- | --- |
| +18 V gate-drive bus | 50 mA | Vaidahi | 900 mW | 900 mW |
| +12 V | 250 mA | Vaidahi | 3 W | 3.75 W (η 0.8) |
| +5 V | 60 mA | Vaidahi | 300 mW | 375 mW (η 0.8) |
| +3.3 V logic | 60 mA | Vaidahi | 198 mW | 1.08 W (η 0.18) |

| Net load on the 18 V rail | 6.105 W |  |
| --- | --- | --- |
| Target with margin | 7.937 W |  |
| Main rail current at target | 441 mA |  |

[x] Size the flyback on this target power

Discontinuous-conduction flyback from the 400 V link, sized at the lowest input. **Draft**: DCM/BCM only; the loss terms are first-pass estimates. Values marked as placeholders are proposals from the requirements document, not measurements.

### Output (the input range comes from the system tab)

Output power (when not linked) *W* Output voltage *V* Rectifier drop *V* Target efficiency *(0 to 1)*

### Design choices

Switching frequency *kHz* Duty at minimum input Reflected voltage *V* Clamp / reflected voltage Leakage (placeholder)*% of Lp*

### Parts and limits

Switch rating *V* Derating limit*%* Rds(on) hot (placeholder) *Ω* Turn-off time (placeholder) *ns* Coss (placeholder) *pF* 18 V ripple target *mV* Output capacitor ESR (placeholder) *mΩ*

### Result at 7.937 W from the requirements tab

| Magnetizing inductance Lp | 2.44 mH |  |
| --- | --- | --- |
| Turns ratio Np:Ns | 7.979 |  |
| Input power | 11.34 | W |
| Loss budget | 3.4 | W |
| Switch peak Vds | 675 | V (56.3% of rating) |
| Rectifier reverse voltage | 74.4 | V |
| Output capacitance (minimum) | 503 µF |  |
| ESR limit for the ripple target | 33.2 | mΩ |

### Operating points

| Input | Mode | Duty | Primary peak | Primary rms | Secondary peak | Secondary rms | Switch + diode + clamp loss |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 300 V | DCM | 0.2 | 0.378 A | 0.0976 A | 3.02 A | 0.941 A | 1.32 W |
| 400 V | DCM | 0.15 | 0.378 A | 0.0845 A | 3.02 A | 0.941 A | 1.44 W |
| 450 V | DCM | 0.133 | 0.378 A | 0.0797 A | 3.02 A | 0.941 A | 1.52 W |

- D + D2 = 0.6 at 300 V: DCM with margin.
- Switch peak Vds 675 V against a 960 V derated limit (80% of 1200 V). Excludes leakage ringing above the clamp.
- Switch, diode and clamp losses up to 1.52 W against a total loss budget of 3.4 W (Pout/eta - Pout). Core and winding loss still to be added from OpenMagnetics.
- Output capacitance of at least 503 µF meets 100 mV (first-order estimate).

### Frequency sweep

Higher frequency shrinks Lp and the core but raises switching loss; the peak current is set by power, input and duty, not by frequency. Core and winding loss come from the hand-off tab.

File hand-off to OpenMagnetics. This page cannot call your computer directly, so: (1) copy the job below into a file called `job.json`; (2) run `python om_runner.py job.json` on your computer (needs `pip install PyOpenMagnetics`); (3) load the `job.result.json` it writes. The search for cores and windings takes about a minute.

### Quickest route: one file

Copy the whole script below into a file called `run_workbench.py` and run it (`python run_workbench.py`). It holds this study's job, offers to install PyOpenMagnetics if it is missing, runs the auxiliary-supply transformer and the PFC inductor, and writes a result file next to itself. Then load that file in step 3. Add `--no-advise` to skip the core search (seconds instead of minutes). OpenMagnetics designs the magnetic parts and returns their waveforms and losses; the switches, control, clamp, thermal design and EMI stay in the workbench.

### Or step by step: 1. Job file

### 2. Runner

The runner script is in the project files next to this workbench (`runner/om_runner.py`). Use `--no-advise` to skip the core search and get only the inductance and currents in a few seconds.

### 3. Result file

or paste the result JSON here:

The sized flyback is built with real parts: inductance, frequency, reflected voltage and efficiency all drift. Samples are uniform between the limits, with the input voltage and load drawn across their whole ranges. Seeded, so a run repeats.

Samples Seed Inductance tolerance *±%* Frequency tolerance *±%* Reflected-voltage tolerance *±%* Efficiency tolerance *±%* Lightest load*% of full*

| Samples that leave DCM (D + D2 above 1) | 0% |  |
| --- | --- | --- |
| Worst-corner D + D2 (all tolerances stacked) | 0.685 |  |
| 99th percentile of D + D2 | 0.593 |  |
| Primary peak current, median / 99th / largest | 0.28 / 0.388 / 0.405 A |  |
| Switch peak Vds, median / largest | 599.1 / 685.3 V |  |

- Stays in DCM even with every tolerance at its worst.

**D + D2 (1.0 is the DCM limit)**

**Primary peak current**

Enter each part's rating from its datasheet. A blank rating is flagged as not entered, never as a pass. Prefilled: the switch (1200 V) and the 18 V capacitor (100 V) from the SRM board netlist.

Voltage limit*% of rating* Current limit*% of rating*

| Part | Stress | Applied | Rating | Limit | Used |  |
| --- | --- | --- | --- | --- | --- | --- |
| Q1 | Primary switch, drain-source peak | 675 V | V | 80% | 56.3% | OK |
| D1 | Secondary rectifier, reverse voltage | 74.4 V | V | 80% | 24.8% | OK |
| C3 | 18 V bulk capacitor, voltage | 18 V | V | 80% | 18% | OK |
| Q1 | Primary switch, peak current | 0.3779 A | A | 80% | 7.56% | OK |
| D1 | Secondary rectifier, peak current | 3.015 A | A | 80% | 37.7% | OK |

Every calculation behind the results for the 2 kW induction heater: the equation, the values put into it, the result, and the criterion it is judged against. It recalculates with every entry. A row with a status is tied to a check, so it always agrees with the rest of the workbench; rows without one are intermediate values.

Show

### System: power chain and efficiency

The chain runs from the mains to the output; each block divides its output power by its efficiency.

| Quantity | Equation | With the values | Result | Acceptance criterion | Status |
| --- | --- | --- | --- | --- | --- |
| Output power | Pout = sum of the outputs | 2000 W | **2000** W |  |  |
| Power at the DC link | Plink = Pstage,in + Paux,in | 2105.3 W | **2105** W |  |  |
| Power from the mains | Pmains = Pin of the first block (EMI filter, surge and inrush) | 2142.3 W | **2142** W |  |  |
| Overall efficiency | η = Pout / Pmains | 2000 / 2142.3 | **0.9336** | at least the target 85% | pass |
| Loss in EMI filter, surge and inrush | Ploss = Pin × (1 − η) |  | **4.93** W |  |  |
| Loss in Totem-pole PFC | Ploss = Pin × (1 − η) |  | **32.06** W |  |  |
| Loss in Half-bridge series-resonant inverter | Ploss = Pin × (1 − η) |  | **93.95** W |  |  |
| Loss in Auxiliary supply | Ploss = Pin × (1 − η) |  | **3.401** W |  |  |

### Mains filter, surge and inrush

Differential-mode estimate only. Common-mode noise is not predicted.

| Quantity | Equation | With the values | Result | Acceptance criterion | Status |
| --- | --- | --- | --- | --- | --- |
| Filter corner | fc = 1 / (2π √(L·C)) | L = 155 µH, C = 1.3 µF | **11210** Hz |  |  |
| First-harmonic ripple current | I1 = 4 ΔIpp / π² | ΔIpp = 5.937 A (phases added) | **2.406** A |  |  |
| Noise at the first harmonic | V = 20 log10( 50 Ω × I1 / (n² √2) / 1 µV ) | n = 3, f = 195 kHz | **139.5** dBµV |  |  |
| Limit at that frequency | Class B average limit, interpolated in log f | Class B | **53.82** dBµV |  |  |
| Attenuation needed | need = V − limit + margin | 139.5 − 53.82 + 5 | **90.69** dB |  |  |
| Attenuation of the filter | att = 40 × stages × log10(f / fc) | 2 × 40 × log10(195 kHz / 11.2 kHz) | **99.23** dB |  |  |
| Worst spare attenuation over the harmonics | min over n of (att − need) |  | **8.539** dB | at least 0 dB | pass |
| Earth leakage | I = 2π f V Cy | f = 50 Hz, V = 277 V, Cy = 5.3 nF | **0.4612** mA | at most 5 mA | pass |
| Largest X-capacitor discharge resistor | R = t / (Cx,total × ln(Vpk / 60 V)) | t = 10 s, Cx = 2.6 µF | **2050000** Ω | entered 230 kΩ at most this | pass |
| Inrush peak current | I = Vpk / Rlimiter | Vpk = 391.7 V, R = 12 Ω | **32.64** A | at most 55 A | pass |
| Energy into the limiter per start | E = ½ C V² | C = 4.3 mF, V = 391.7 V | **329.9** J | at most 70% of its rating | pass |
| Varistor continuous rating | Vmov ≥ 1.15 × Vac,max | needed 318.5 V | **320** V ac | at least 318.5 V | pass |
| Line current | I = Pin / (Vac,min × PF) |  | **11.99** A | at most 80% of the 25 A supply = 20 A | pass |
| Filter, limiter and discharge loss | P = I²·DCR + Plimiter + V² / Rdischarge |  | **4.93** W |  |  |

### Totem-pole PFC

Continuous-conduction sizing at a set ripple ratio. Capacitor hold-up uses the ideal energy formula.

| Quantity | Equation | With the values | Result | Acceptance criterion | Status |
| --- | --- | --- | --- | --- | --- |
| Input power | Pin = Pout / η | 2105.3 / 0.985 | **2137** W |  |  |
| Line current, rms at the lowest mains | Iin = Pin / (Vac,min × PF) | 2137.3 / (180 × 0.99) | **11.99** A |  |  |
| Peak line current per phase | Ipk,ph = √2 × Iin / phases | √2 × 11.99 / 2 | **8.481** A |  |  |
| Inductor ripple current | ΔI = ripple ratio × Ipk,ph | 35% × 8.481 | **2.968** A pk-pk |  |  |
| Inductance per phase | L = Vbulk / (4 f ΔI) | 400 / (4 × 65 kHz × 2.968) | **0.0005183** H | at least 20 µH (practical) | pass |
| Inductor peak current | Ipk,L = Ipk,ph + ΔI / 2 |  | **9.965** A |  |  |
| Inductor rms current | Irms,L = Ipk,ph / √2 (ripple neglected) |  | **5.997** A |  |  |
| Boost headroom | Vbulk > √2 × Vac,max | 400 V against 391.7 V | **8.263** V | positive | pass |
| Capacitance for the ripple allowed | C = Pin / (2π fline × ΔV × Vbulk) | ΔV = 20 V | **0.0008504** F |  |  |
| Capacitance for hold-up | C = 2 Pin t / (Vbulk² − Vmin²) | t = 20 ms, Vmin = 290 V | **0.001126** F | at most the capacitance at −20% tolerance | pass |
| Bulk ripple with the capacitor entered | ΔV = Pin / (2π fline × C × Vbulk) | C = 4.3 mF (low corner 3.44 mF) | **4.944** V pk-pk | at most 20 V at the low corner | pass |
| Switch voltage | Vds = Vbulk × (1 + overshoot) | 5% overshoot | **420** V | at most 80% of 650 V = 520 V | pass |

### Half-bridge series-resonant inverter (induction heater)

First-harmonic model: the square wave is represented by its fundamental, load resistance fixed, operation above resonance.

| Quantity | Equation | With the values | Result | Acceptance criterion | Status |
| --- | --- | --- | --- | --- | --- |
| Resonant frequency | f0 = 1 / (2π √(L·C)) | L = 125 µH, C = 0.43 µF | **21710** Hz |  |  |
| Quality factor | Q = 2π f0 L / (Rwork + Rcoil) | 2π × 21.7 kHz × 125 µH / 5.5 Ω | **3.1** |  |  |
| Fundamental of the bridge voltage | Vf = 2 Vdc / π | Vdc = 400 V | **254.6** V pk |  |  |
| Power | P = (Vf² / 2) × Rwork / (R² + X²), X = 2π f L − 1 / (2π f C) | solved for f with P = 2000 W | **2000** W | equal to the power wanted | pass |
| Operating frequency, nominal bus | f from the power equation (bisection above f0) |  | **26970** Hz | between 23.4 kHz and 60 kHz at every bus corner | pass |
| Power available at the lowest frequency, low bus | P at f = fLo, Vdc low |  | **4225** W | at least 2000 W | pass |
| Coil current, peak | Ipk = Vf / √(R² + X²) |  | **27.47** A |  |  |
| Phase of the current | φ = atan(X / R) |  | **53.6** ° |  |  |
| Current at turn-off | Ioff = Ipk × sin φ |  | **22.11** A |  |  |
| Current needed for zero-voltage turn-on | Ioff ≥ 2 Qoss / td | 2 × 100 nC / 200 ns | **1** A | smallest Ioff at the three bus corners (21.5 A) at least 1.5 × this | pass |
| Switch rms current | Isw = Ipk / 2 |  | **13.74** A |  |  |
| Capacitor peak voltage | Vc = Ipk / (2π f C) |  | **377** V | within the derated rating | pass |
| Coil peak voltage | Vcoil = Ipk × 2π f L |  | **582** V | within the insulation limit | pass |
| Switch voltage | Vds = Vdc,high × (1 + overshoot) | overshoot 10% | **462** V | at most 520 V | pass |
| Losses at the nominal corner | Pcond = 2 Isw² Rds; Poff = V Ioff tf f; Pcap = Irms² ESR |  | **93.95** W (total incl. coil) |  |  |
| Efficiency to the workpiece | η = Pwork / Pin |  | **0.9551** |  |  |

### Auxiliary supply (flyback, discontinuous conduction)

Sized at the lowest link voltage; checked at the three corners.

| Quantity | Equation | With the values | Result | Acceptance criterion | Status |
| --- | --- | --- | --- | --- | --- |
| Input power | Pin = Pout / η | 7.937 / 0.7 | **11.34** W |  |  |
| Primary inductance | Lp = η Vin,min² Dmax² / (2 Pout f) | Vin,min = 300 V, Dmax = 0.2, f = 65 kHz | **0.002442** H |  |  |
| Turns ratio | n = Vr / (Vo + Vf) | 150 / (18 + 0.8) | **7.979** |  |  |
| Primary peak current | Ipk = √(2 Pin / (Lp f)) |  | **0.3779** A |  |  |
| Primary duty | D = Ipk Lp f / Vin |  | **0.2** |  |  |
| Secondary conduction time | D2 = Ipk Lp f / Vr |  | **0.4** |  |  |
| Conduction mode margin | D + D2 \< 1 |  | **0.6** | below 0.9 for margin | pass |
| Primary rms current | Irms = Ipk √(D / 3) |  | **0.09758** A |  |  |
| Secondary peak and rms current | Is,pk = n Ipk; Is,rms = Is,pk √(D2eff / 3) | D2eff = min(D2, 2 Iout / Is,pk) | **0.9415** A rms |  |  |
| Switch peak voltage | Vds = Vin,max + clamp × Vr | 450 + 1.5 × 150 | **675** V | at most 960 V | pass |
| Rectifier reverse voltage | PIV = Vo + Vin,max / n |  | **74.4** V |  |  |
| Worst-case switch, diode and clamp loss | Pcond + Poff + Pcoss + Pdiode + Pclamp |  | **1.518** W | at most 70% of the budget 3.4 W | pass |
| Output capacitance | C = Iout (1 − D2eff) / (f × (ripple − ESR × Is,pk)) |  | **0.0005032** F | finite: ESR below 33.2 mΩ | pass |
| Energy balance | ½ Lp Ipk² f / Pin = 1 |  | **1** | equal to 1 (internal consistency) | pass |

### Interface and control (heater)

Power setpoint to frequency, timer resolution, vessel detection. Utensil classes are assumptions until measured.

| Quantity | Equation | With the values | Result | Acceptance criterion | Status |
| --- | --- | --- | --- | --- | --- |
| Setpoint converter step | ΔP = (Pmax − Pmin) / 2^bits | (2000 − 200) / 2^10 | **1.758** W |  |  |
| Setpoint noise | noise = noise counts × step / Pmax |  | **0.1758** % | at most the hysteresis 0.5% | pass |
| Lowest power frequency control holds | P at f = fmax, high bus |  | **110.9** W | at most the lowest power asked for (200 W) | pass |
| Highest power available | P at f = fLo, low bus |  | **4225** W | at least 2000 W | pass |
| Frequency step per timer count | Δf ≈ f² / fclk | fclk = 100 MHz | **7.275** Hz (at full power) |  |  |
| Power step per count | ΔP/P = \|dP/df\| × Δf / P |  | **0.1635** % | at most 1% | pass |
| Weakest allowed vessel, resistance seen | Rtot = Rwork × multiplier + Rcoil | Ferromagnetic pan, small or off-centre | **2.32** Ω |  |  |
| Strongest refused utensil, resistance seen | Rtot as above |  | **1.26** Ω | allowed over refused by at least 1.3 × | pass |
| Timing accuracy for a 10% resistance error | δt = 0.1 / (tan φ × 2π fprobe) | fprobe = 30 kHz | **122.5** ns | at least 5 timer counts (50 ns) | pass |
| Current rise when the vessel is lifted | Ipk without the vessel ÷ Ipk with it, at the full-power frequency |  | **1.242** × | trip set below the switch rating at this current | pass |

What is specific to the 2 kW induction heater and has to be settled with the team before schematic work: the user interface, the control system and its signals, and the microcontroller firmware. Everything listed here is a proposal to discuss, not a decision.

### 1. User interface and power setpoint

Lowest power the user can ask for *W* Highest power the user can ask for *W* Setpoint converter resolution *bits* Noise on the setpoint input *counts* Hysteresis on the setpoint*% of full power* Setpoint filter *ms* Power ramp rate*% per s* PWM timer clock *MHz* High-resolution timer factor (0 for none) *x* Largest acceptable power step per timer count*%* Setpoint to power mapping

#### What the setpoint does to the stage

| Knob position | Power | Frequency (nominal bus) | Frequency step per timer count | Power step per count |
| --- | --- | --- | --- | --- |
| 0% | 200 W | 46.7 kHz | 21.8 Hz | 0.14% |
| 10% | 380 W | 38.4 kHz | 14.8 Hz | 0.139% |
| 25% | 650 W | 33.5 kHz | 11.2 Hz | 0.145% |
| 50% | 1100 W | 30 kHz | 9 Hz | 0.155% |
| 75% | 1550 W | 28.2 kHz | 7.93 Hz | 0.161% |
| 100% | 2000 W | 27 kHz | 7.27 Hz | 0.164% |

| Lowest power frequency control can hold | 110.9 | W, at the highest frequency and bus |
| --- | --- | --- |
| Highest power available at low bus | 4225 | W |
| Setpoint converter step | 1.76 | W per count (0.0879% of full power) |
| Timer clock used | 100 | MHz effective |

#### Checks

- Frequency control reaches the lowest requested power (110.9 W at the highest frequency and bus).
- The stage can reach the highest requested power (4225 W available at low bus).
- Timer resolution gives power steps of at most 0.164%.
- Setpoint noise stays inside the hysteresis band.

Draft: first-harmonic power model of the stage and ideal timer quantisation. Loop dynamics, the setpoint filter and the pan changing the resonance are not modelled.

#### Questions for the discussion

- Potentiometer, encoder or buttons for the power setpoint? With a pot the knob can already be high when power returns, so the safe-start rule below (the heater stays off until the knob has been taken low) is needed.
- Linear or logarithmic mapping, and what is the lowest power worth offering (see the floor check)?
- Which utensils are permitted, and what should the user see when one is refused (a light, a code, a tone)?
- After a vessel is lifted and put back, should heating resume on its own within a short time, or only after the knob is cycled?
- The setpoint input sits on the mains-referenced side of the controller. How is the user protected: an insulated shaft and knob, or an isolated input?
- What does the user see: a light, a bar of lights, or a display with the power in watts?

Notes on the interface

### 2. Safe start and the knob

Rule proposed by the team: whenever power appears, whether restored after an outage or by the user switching on, the heater stays off until the knob has been taken low and then set to the wanted level. Try the logic below; the same state machine will later be checked against the firmware.

Knob counts as low at or below*% of travel* Knob must stay low for *ms* Mains loss longer than this counts as a power cut *ms* Resume on its own if the vessel returns within (0: never) *s* Stop the drive within, after the vessel is lifted *ms*

Knob position *50%* Seconds since the vessel was lifted (for placing it back)

**State:** Off heater off

Press an event to start. The heater can only turn on after power appears, the knob is taken low, then raised with a suitable vessel on the coil.

### 3. Utensils and vessel detection

Which utensils are allowed, how the heater notices one is present, and how it notices the vessel being lifted. The multipliers below scale the coil resistance reflected by the vessel and the coil inductance from the values on the Half-bridge tab. They are assumptions for now: Vaidahi should replace them with measurements of real utensils on the real coil.

| Utensil class | Reflected resistance, x entered | Inductance, x entered | Allowed |  |
| --- | --- | --- | --- | --- |
|  |  |  |  |  |
|  |  |  |  |  |
|  |  |  |  |  |
|  |  |  |  |  |
|  |  |  |  |  |
|  |  |  |  |  |
|  |  |  |  |  |

Probe frequency *kHz* Probe bus voltage *V* Probe length *cycles* Separation wanted between accepted and rejected *ratio*

#### What each utensil does to the stage

| Utensil class | Resistance seen by the probe | Probe current | If heated at the full-power frequency | Coil current then |
| --- | --- | --- | --- | --- |
| Ferromagnetic pan, centred (as entered) allowed | 5.5 Ω | 5.09 A | 2000 W | 27.5 A |
| Ferromagnetic pan, small or off-centre allowed | 2.32 Ω | 6.17 A | 1482 W | 37.4 A |
| Magnetic stainless pan allowed | 4.44 Ω | 5.58 A | 2073 W | 31.3 A |
| Non-magnetic stainless pan refused | 1.26 Ω | 7.11 A | 1141 W | 46.4 A |
| Aluminium or copper pan refused | 0.73 Ω | 9.72 A | 1572 W | 77 A |
| Small ferrous object (spoon, knife) refused | 0.465 Ω | 5.79 A | 162.8 W | 35.1 A |
| No vessel refused | 0.2 Ω | 5.67 A | 0 W | 34.1 A |

#### Checks

- Resistance read from current and phase separates accepted from rejected utensils by a factor of 1.84. Current alone does not: the probe at 30 kHz reads 5.09 to 6.17 A for accepted and 5.67 to 9.72 A for rejected, so the phase must be measured too. (Assumed utensil data.)
- A 10% error in the resistance needs the current-to-voltage timing known to 123 ns at the weakest accepted vessel; one timer count is 10 ns.
- If the vessel is lifted at the full-power frequency (27 kHz), the coil current rises to 34.1 A peak, 1.24 times the normal 27.5 A, until the controller reacts.

Draft. Presence is read from the resistance the coil sees (from the current amplitude and its phase against the drive), which is more reliable than amplitude alone. The utensil data are assumptions. Continuous presence checking while heating uses the same measurement, and a sudden rise in current is also caught by the hardware over-current trip.

### 4. Control system

**Power loop**

The setpoint (after filtering, hysteresis and slew limiting) becomes a power command. The controller estimates input or coil power and adjusts the switching frequency above resonance with a slow PI loop, using the frequency-versus-power table from the Half-bridge tab as feed-forward.

**Soft-switching loop**

Keeps the current lagging the switch voltage by enough to turn off at the current the ZVS check needs. Measure the phase between the coil-current zero-crossing and the drive, and never let the frequency fall below the tuned minimum (the pan and coil change the resonance).

**PFC loops**

A slow voltage loop holds the bus; a fast current loop shapes the line current. Usually run in the same controller at the PFC switching frequency, with its own over-current protection.

**Protection**

Hardware comparators trip the drive on over-current without firmware. Firmware handles bus over and under-voltage, over-temperature, no-load and pan removal (current and frequency signature), and latches faults.

**State machine**

Off, unarmed (waiting for the knob to be taken low), armed, vessel detection, heating, no suitable vessel, fault (latched). After any power-up, switch-on, mains loss longer than a set time or fault, the heater cannot start until the knob has been at its low position. Each transition has an entry condition and a timeout, and every state has a defined safe output.

#### Signals the controller needs

Editable. Add what is missing and delete what is not needed; the list feeds the schematic stage.

| Signal | Direction | Type | Range or form | Rate | Used for |  |
| --- | --- | --- | --- | --- | --- | --- |
|  |  |  |  |  |  |  |
|  |  |  |  |  |  |  |
|  |  |  |  |  |  |  |
|  |  |  |  |  |  |  |
|  |  |  |  |  |  |  |
|  |  |  |  |  |  |  |
|  |  |  |  |  |  |  |
|  |  |  |  |  |  |  |
|  |  |  |  |  |  |  |
|  |  |  |  |  |  |  |
|  |  |  |  |  |  |  |
|  |  |  |  |  |  |  |
|  |  |  |  |  |  |  |
|  |  |  |  |  |  |  |
|  |  |  |  |  |  |  |
|  |  |  |  |  |  |  |
|  |  |  |  |  |  |  |
|  |  |  |  |  |  |  |
|  |  |  |  |  |  |  |

19 signals: 13 inputs (8 analog) and 6 outputs.

#### Questions for the discussion

- Which controller carries both the PFC and the resonant inverter, or are there two? One needs enough timer channels and a fast enough clock for both.
- How is the pan or workpiece detected, and what happens on removal: stop, hold a low power or wait?
- Below the frequency floor, which method: burst (pulse-skipping), phase-shift or a lower bus?
- How is power measured: from the mains side, the bus, or the coil current only?
- Which faults latch until a manual restart, and which restart on their own?

Notes on the control system

### 5. Microcontroller firmware

Proposed modules. Mark each as it moves from proposal to agreed to written to tested on the bench.

| Module | What it does | Status |
| --- | --- | --- |
| Safe-start interlock | Unarmed state after power-up, switch-on, mains loss or fault; knob-low arming with dwell and debounce |  |
| Vessel detection | Probe burst, current and ring-down measurement, classification, continuous presence check while heating, fast shut-off on removal |  |
| Hardware abstraction | Clocks, ADC with DMA, timers, comparators, GPIO, watchdog |  |
| PWM and dead-time driver | Complementary outputs, dead time, frequency update at the period boundary, hardware trip |  |
| Measurement and scaling | ADC scaling, offset calibration, filters, power estimate |  |
| PFC control | Voltage and current loops, line synchronisation, soft start |  |
| Power and frequency control | Setpoint mapping, PI loop, feed-forward table, burst or phase-shift below the frequency floor |  |
| Soft-switching tracking | Phase measurement and the minimum-frequency guard |  |
| Protection and faults | Thresholds, debounce, latching, fault codes, derating |  |
| State machine | States, transitions, timeouts, safe state on reset or watchdog |  |
| User interface | Setpoint input, start and stop, indication |  |
| Logging and tuning port | Serial output of measurements for the bring-up and feedback stage |  |
| Test harness | Host-side simulation of the loops against the workbench model, and hardware-in-the-loop later |  |

#### Questions for the discussion

- Which controller family? Candidates to evaluate (not selected): a TI C2000 part, an STM32G4 with its high-resolution timer, or a Microchip dsPIC33.
- Does the product need functional-safety software measures (appliance or machine standards)? Confirm which standard applies before writing safety-related code.
- Toolchain and repository: compiler, build system, unit tests on the host, version control, code review by a named engineer.
- How are the control loops tuned: first in simulation against the workbench model, then on the bench with logged data?

Notes on the firmware

0 unreasonable value(s), 0 failing and 1 to check for the 2 kW induction heater. Unreasonable values come first, then failures. Under each one are the inputs that move it to pass: change them here and the result updates at once.

### To check

check **Auxiliary supply**

The transformer has not been cross-checked with OpenMagnetics.

**To reach pass:** Export the job on the hand-off tab, run om_runner.py, and load the result file.

Edit this on its own tab.

### Carried to bring-up (these do not hold the design back)

**EMI filter, surge and inrush**

Common-mode noise is not predicted, and filter parasitics that limit attenuation above about 1 MHz are not modelled.

**Closed by:** Common-mode noise and filter parasitics: pre-compliance scan on the first prototype.

**Half-bridge series-resonant inverter**

Efficiency 95.51% (workpiece power over link power) comes from a model with a fixed load and placeholder device values. A time-domain check of the ideal circuit gave 12% more turn-off current than this model, so turn-off loss is probably understated.

**Closed by:** Turn-off current and loss of the resonant stage: compare with a measured switching waveform on the bench.

6 of 26 inputs for the 2 kW induction heater are still template values or blank, grouped by who supplies them. Each line says where the value comes from.

### Vaidahi

| Input | Now | Status | How to get it |
| --- | --- | --- | --- |
| Switch output charge (nC) | 100 | template value | Datasheet |
| Switch fall time (ns) | 30 | template value | Datasheet at the operating current |
| Resonant capacitor ESR (mΩ) | 10 | template value | Datasheet at the operating frequency |

### Aman

| Input | Now | Status | How to get it |
| --- | --- | --- | --- |
| PFC switch voltage rating (V) | 650 | template value | From the chosen device datasheet |
| Flyback leakage inductance (% of Lp) | 2 | template value | Measure on the wound transformer (short the secondary) |
| Overall efficiency target (0 to 1) | 0.85 | template value | Product requirement |

A dry run takes the workbench from template values to real ones, one application at a time. This page lists who enters what, which inputs are still template values, and a snapshot of the current results to paste into notes or a review. The Failures and fixes and Template values tabs hold the working lists.

### Run sheet

1. **Vaidahi**: Measure the coil with the workpiece in place and enter L and the resistances on the Half-bridge tab.
2. **Vaidahi**: Choose the switch and the resonant capacitor; enter their ratings and datasheet values on the same tab.
3. **Vaidahi**: Enter the rail currents of the heater control board under Auxiliary supply, Loads.
4. **Aman**: Confirm the mains range, the efficiency target and the supply rating on the System tab; choose the inrush limiter and varistor and enter their ratings on the filter tab.
5. **Aman**: Export the auxiliary-supply job from Magnetics hand-off, run om_runner.py on your computer, and load the result.
6. **Aman**: Read the list on the System tab, and for each open item decide: change the design, or accept it with a reason written down.
7. **Everyone**: Compare what the workbench predicts with the first bench measurements and record the differences: they are what raises a model from Draft.

### Snapshot

Showing the 16 of 23 checks that apply to the 2 kW induction heater. Each test reproduces a number from outside the workbench, or an identity the model must satisfy. **Draft** means the target is a figure we derived earlier, not an independent source: it checks the arithmetic, not the physics.

| Check | Result | Target | Source | Status |  |
| --- | --- | --- | --- | --- | --- |
| Infineon PFC inductor ripple | 9.9216 A | 9.9 | AN101816: 157 uH, 405 V, 65 kHz gives 9.9 A peak-to-peak | Reference-validated | pass |
| Flyback energy balance | 1 | 1 | Identity: 0.5 Lp Ipk^2 f = P_in at the design point | Reference-validated | pass |
| Flyback duty round trip | 0.2 | 0.2 | Operating point at Vin_min with the sized Lp must return the chosen Dmax | Reference-validated | pass |
| Flyback primary peak current against OpenMagnetics | 0.60471 A | 0.59991 | Analytic model evaluated at OpenMagnetics 1.7.44 Lp and n, 375 V in, 30 W; OM peak 0.5999 A | Reference-validated | pass |
| Flyback primary RMS current against OpenMagnetics | 0.20078 A | 0.20194 | Same run; OM RMS 0.2019 A | Reference-validated | pass |
| Flyback secondary RMS current against OpenMagnetics | 2.9927 A | 2.9787 | Same run; OM RMS 2.979 A | Reference-validated | pass |
| Series-resonant power at resonance | 6095.5 W | 6095.5 | Identity: at resonance P = (2 Vdc / pi)^2 / 2 x Rwork / (Rwork + Rcoil)^2 | Reference-validated | pass |
| Series-resonant frequency solve returns the target power | 2000 W | 2000 | The solved frequency, put back into the power formula, must give the target | Reference-validated | pass |
| Series-resonant power against time-domain simulation | 2000 W | 2006.7 | RK4 simulation of the ideal circuit at 25832.3 Hz gives 2006.664 W | Reference-validated | pass |
| Series-resonant peak current against time-domain simulation | 29.173 A | 28.705 | RK4 simulation of the ideal circuit at 25832.3 Hz gives 28.705 A | Reference-validated | pass |
| Resonant capacitor voltage against time-domain simulation | 359.48 V | 359.89 | RK4 simulation of the ideal circuit at 25832.3 Hz gives 359.894 V | Reference-validated | pass |
| Switch turn-off current against time-domain simulation | 23.913 A | 27.039 | RK4 simulation of the ideal circuit at 25832.3 Hz gives 27.039 A. The fundamental model is about 12% low here, so turn-off loss is likely understated | Reference-validated | pass |
| Class B average limit at 150 kHz, 500 kHz and 1 MHz | 148 dBuV | 148 | CISPR 32 / EN 55032 Class B average limits as recalled: 56 dBuV falling to 46 dBuV across 150 to 500 kHz, then 46 dBuV. Confirm against the standard text | Draft | pass |
| X-capacitor discharge identity | 1 s | 1 | Identity: R x C x ln(Vpk / 60) = t at the largest allowed resistor | Reference-validated | pass |
| Heater never starts until the knob has been taken low | 1 | 1 | Safe-start rule from the team: after power-up, switch-on, a mains loss or a fault, only a knob at its low position arms the heater | Reference-validated | pass |
| Lifting the vessel stops the heater and it stays off until the knob is cycled | 1 | 1 | Presence rule from the team; resume window set to zero | Reference-validated | pass |

The stages after system design. Each opens only when the one before has passed, so nothing is selected, drawn or laid out on top of an unresolved design.

1. **1. System design** in progress

   Every block passes its checks and the system checks pass. This is the stage in progress.
   - The block models agree with their references
   - No fail or check outstanding in the list on the System tab
2. **2. Component selection** locked

   Parts chosen automatically in this order of preference: LCSC, then Digi-Key, then Mouser. A custom inductor only for the special cases that OpenMagnetics flags.
   - Each part meets the derated stress for its role
   - Availability, price and footprint recorded with the source and date
   - Constraint: vendor catalogues need their own API access or an exported parts list; this page cannot fetch them, so this stage runs as a local script on your computer, like the OpenMagnetics runner. Keys stay with you.
3. **3. Schematic acceptance** locked

   The schematic is generated in KiCad from the selected parts and accepted by a named engineer against a checklist.
   - Electrical rules check clean
   - Every net and value traces to a block result
   - Sign-off recorded by a person
4. **4. PCB placement and routing** locked

   Placement and routing against the layout rules for each switching cell, with EMI-driven constraints.
   - Hot-loop area, creepage and clearance, return-path and decoupling rules checked
   - Design rules check clean
   - Review by a named engineer
5. **5. Bring-up and tuning** locked

   A bring-up document: power-up sequence, sequential tests with expected values and limits. Measured results come back into the workbench to tune the models and requalify the system and application.
   - First power-up and anything on mains stays with a named person
   - Each test has an expected value from the models
   - Measured values update the model status from Draft toward Bench-validated