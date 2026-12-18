# Coil and vessel field model, 18 December 2026

**For:** Vaidahi (induction heater: coil, inverter, vessel detection), Aman (system), Sharat (for awareness)
**Applies to:** the 2 kW induction heater. The solver is general and can be used for any round coil over round conducting parts.

## Summary

Until now the coil's inductance (125 µH), the resistance the pan reflects (5.3 Ω) and the winding resistance (0.2 Ω) were placeholders. So was the whole utensil table used for vessel detection: rough guesses of how each kind of pan scales those values. These numbers drive the inverter's operating frequency, currents, losses and protection, so they should come from physics, not guesses.

This change adds a **field model of the coil and the vessel**: a finite-element (FEM) calculation of the magnetic field and the eddy currents it drives in the pan.

- It is checked against **exact textbook solutions** (agreement within 0.3%).
- It is cross-checked with **Elmer**, an established open-source FEM code, on the same geometry (agreement within 0.33%).
- It runs in about one second per case, so the workbench can use it routinely.
- The workbench now loads its results. The inverter stays at "check" while the coil values are placeholders, come from the template coil, or were computed at the wrong frequency.

**We do not have our coil's drawing yet**, so the results below are for a **template coil**: typical dimensions for a 2 kW domestic hob coil. The absolute numbers will change with our coil. The findings about how pans behave will not.

---

## What the model does

The coil and pan are round and centred, so the problem can be solved on one radial slice (axisymmetric). The model calculates, for a given frequency:

- **L**: the coil inductance with the vessel in place
- **Rwork**: the resistance the vessel reflects into the coil, i.e. the power that heats it, divided by the current squared
- **Rcoil**: the coil's own resistance. That is the DC resistance of the Litz wire at its working temperature (100 °C) with its twist (lay factor), plus the **proximity loss**: the eddy currents the field induces in each strand, using Sullivan's formula for fine Litz strands.

It includes the ferrite bars under the coil (smeared into a layer with direction-dependent permeability), the glass gap, and the pan's bottom and walls.

**Inputs** are two plain files in `magnetics/coils/`:
- **coil file**: turns, inner radius, pitch, turn cross-section, Litz strands and diameter, ferrite, and gap to the pan
- **utensil file**: one entry per kind of vessel, with material and dimensions. The material values are typical handbook figures at about 200 °C, stated with their basis.

---

## How we know it is right

### 1. Against exact solutions

| Case | Exact | Field model | Error |
|---|---|---|---|
| Air-core coil, 5 turns: inductance (Maxwell/Grover filament sum) | 2.7585 µH | 2.7544 µH | −0.15% |
| Same coil 5 mm under thick aluminium, 27 kHz: change in R (Dodd and Deeds) | 5.7495 mΩ | 5.7477 mΩ | −0.03% |
| Same, change in L | −1.2190 µH | −1.2179 µH | +0.09% |
| Same coil under magnetic steel (µr 100, 3 MS/m): change in R | 76.152 mΩ | 76.167 mΩ | +0.02% |
| Same, change in L | −0.3538 µH | −0.3532 µH | +0.15% |

In every case, the resistance from the coil's flux and the resistance from summing the eddy-current losses in the pan agree to within 0.001%. That is a built-in energy-balance check.

### 2. Against Elmer

Elmer is a mature FEM code maintained by CSC in Finland. We run it in Docker, built from the Elmer developers' own Ubuntu packages. It uses its own mesh (Gmsh), assembly and solver, so it shares nothing with our code except the geometry.

| Case | Field model | Elmer | Difference |
|---|---|---|---|
| Coil over magnetic-steel half-space: R | 76.22 mΩ | 76.20 mΩ | +0.03% |
| Same: L | 2.3945 µH | 2.4025 µH | −0.33% |
| Template hob coil, ferrite, steel pan: R | 3.1310 Ω | 3.1319 Ω | −0.03% |
| Same: L | 54.685 µH | 54.775 µH | −0.16% |

Elmer takes 30 to 120 s per case and our model about 1 s, so the workbench uses ours and Elmer stays as the independent check.

One thing we learned along the way: the mesh inside the metal must be finer than the **skin depth**, the depth the current flows in (0.15 mm in steel at 27 kHz). At a quarter of a skin depth the resistance was 0.7% high; at a tenth it is within about 0.1%. The model now meshes at a tenth by default.

---

## Results for the template coil, 27 kHz

Template coil: 26 turns from 25 to 90 mm radius, 300 × 0.1 mm Litz, ferrite bars below, 7 mm to the pan.

| Utensil | Allowed | Coil L | Rwork | Rcoil | Rwork × steel pan | L × steel pan | Old guess (R × / L ×) |
|---|---|---|---|---|---|---|---|
| Steel pan, 22 cm, centred | yes | 58.6 µH | 3.62 Ω | 0.095 Ω | 1 | 1 | 1 / 1 |
| Steel pan, 12 cm (stands in for small or off-centre) | yes | 75.2 µH | 2.74 Ω | 0.095 Ω | 0.76 | 1.28 | 0.4 / 0.95 |
| Magnetic stainless pan | yes | 83.3 µH | 5.90 Ω | 0.095 Ω | 1.63 | 1.42 | 0.8 / 0.97 |
| Non-magnetic stainless pan, 1 mm | no | 36.3 µH | 2.31 Ω | 0.094 Ω | 0.64 | 0.62 | 0.2 / 0.9 |
| Aluminium pan | no | 33.4 µH | 0.19 Ω | 0.094 Ω | 0.054 | 0.57 | 0.1 / 0.8 |
| Spoon (4 cm magnetic stainless disc) | no | 115 µH | 0.105 Ω | 0.096 Ω | 0.029 | 1.96 | 0.05 / 0.99 |
| No vessel | no | 115.4 µH | 0 | 0.096 Ω | 0 | 1.97 | 0 / 1 |

**Sensitivity of the steel pan to frequency:** 3.0 Ω at 20 kHz, 3.6 Ω at 27 kHz, 4.9 Ω at 45 kHz, 5.8 Ω at 60 kHz. That is roughly proportional to f^0.6, while L falls from 63 to 50 µH.

**Sensitivity to steel permeability:** µr 50 gives 2.7 Ω; µr 100 gives 3.6 Ω; µr 400 gives 5.8 Ω. Steel saturates at the surface field of a hob, so its effective permeability is the largest single uncertainty in the model. It is why a measurement of the real coil and pan is still needed.

---

## What this changes in the design

### 1. The inductance changes a lot with the vessel, so the old utensil table was wrong where it matters

The old table assumed L stays within 0 to 20% of its value whatever is on the coil. In fact:
- non-magnetic pans **halve** it (eddy currents push the field out);
- removing the pan **doubles** it (from 58.6 to 115 µH).

### 2. Non-magnetic pans can drive the inverter onto resonance: the main protection hazard

With L halved, the tank's resonant frequency rises by about 40%, up to the frequency the inverter uses for full power. If the inverter ever ran at full power with such a pan, the ideal circuit gives about **98 A peak with a stainless pan and several hundred amps with an aluminium pan**. In practice only the protection limits that.

| Template coil, same capacitor | Full-power current, old guessed table | Full-power current, field model |
|---|---|---|
| Steel pan (normal) | 26.9 A | 33.5 A |
| Non-magnetic stainless pan | 48.3 A | **98 A** |
| Aluminium pan | 78.7 A | **hundreds of amps** (limited only by protection) |
| Pan lifted off | 37.0 A | 13.7 A (the current **falls**, because L doubles) |

These figures use the template coil with the unchanged 0.43 µF capacitor (operating at 42 kHz), so the exact values will move with our coil. The mechanism will not. It means:
- **Vessel detection must refuse non-magnetic pans before any power is applied.** The probe already runs at reduced voltage (100 V) and is safe.
- **The hardware over-current trip must act within a few cycles,** independent of the firmware.
- **Lifting the pan is not the worst case.** The earlier review assumed it was. A non-magnetic pan placed on the coil is.

### 3. Resistance alone does not reliably tell pans apart, so detection now uses inductance too

The weakest accepted vessel (the small steel pan, 2.84 Ω) and the strongest refused one (non-magnetic stainless, 2.41 Ω) differ by only 1.18 times, against the 1.3 times the workbench asks for. Inductance separates them clearly (75 µH against 36 µH).

The probe already measures current amplitude and phase. Those give the full impedance: its real part is the resistance, and its reactance gives the inductance once the resonant capacitor's reactance is subtracted, L = (X + 1/(ωC)) / ω. **The workbench's detection check (`ctl.detect`) now accepts a pan only if both of these hold:**
- its resistance is at least the weakest accepted pan's;
- its inductance lies in the accepted range.

Each refused class is rejected by whichever test gives the most margin. The margin is the smallest over all refused classes. The vessel table on the Application notes tab has two new columns, "Coil inductance" and "Refused by", and the Calculations tab shows the steps.

**The catch is the capacitor tolerance.** The inductance reading is only as good as our knowledge of C: a tolerance of tol shifts it by tol / (ω² C). With the template coil:

| Capacitor tolerance | Uncertainty in L at the 30 kHz probe | Detection margin | Result |
|---|---|---|---|
| ±5% | ±3.3 µH | 1.40 × (non-magnetic pan, by inductance) | pass |
| ±10% | ±6.5 µH | 1.22 × | check |
| ±20% | ±13 µH | 1.18 × (back to resistance alone) | check |

So either specify the resonant capacitor at **±5% or better** (polypropylene film parts usually are), or **calibrate out** the tolerance: measure the empty coil's reactance once in production and store it. The second is the more robust option. It also removes the coil's own inductance spread.

A new reference test (`ctl.detectRL`) checks the calculation against a hand-worked case: 100 µH accepted, 50 µH refused at equal resistance, 0.5 µF ±5% at 30 kHz gives a margin of 1.8401.

### 4. The coil's own loss is smaller than the placeholder

For the template coil the winding resistance is **0.095 Ω** (0.093 Ω DC at 100 °C plus 0.002 Ω proximity loss), not 0.2 Ω. That is about 36 W of copper loss instead of 75 W at full power. Whether this holds depends on our coil's Litz.

---

## Using it

### From the workbench

Open the **Half-bridge series-resonant inverter** tab and find **Coil and vessel from the field model**:

1. **Load the result file.** The table shows every utensil, with the frequency and permeability sensitivity below it.
2. **Use these coil values** copies L, Rwork and Rcoil of the reference pan into the coil inputs.
3. **Use this utensil table** replaces the guessed multipliers in vessel detection.

The inverter shows these checks until everything lines up:

| Check | Meaning |
|---|---|
| `fem.none` | Coil values are placeholders (no result loaded) |
| `fem.template` | The result is for the template coil, not our drawing |
| `fem.differ` | The entered values differ from the result (keep them only with a reason, e.g. an LCR measurement) |
| `ctl.detect` | (Application notes tab) Accepted and refused pans must differ by the wanted margin in resistance, or in resistance and inductance together, allowing for the capacitor tolerance |
| `fem.freq` | The result was computed at a different frequency from the one the inverter runs at. It shows the interpolated values, and you re-run at the frequency it gives. The operating frequency depends on the coil values, so one or two rounds settle it. |

### From the command line (in `magnetics/`)

```
uv sync                                                    # once: sets up Python with numpy, scipy, matplotlib
uv run python fem/coil_model.py coils/template-2kW-hob.json coils/utensils.json --f 27000
uv run python fem/validate.py                              # re-runs the checks against exact solutions
uv run python elmer/cross_check.py                         # Elmer cross-check (needs Docker; see elmer/Dockerfile)
```

From `workbench/`, `node tests/harness.js --vessel --fem ../magnetics/coils/<coil>.result.json --apply` prints the study with the coil applied, including the per-utensil currents shown above.

---

## What we need from you

**Vaidahi**, for our coil: a drawing or the values below, so the template can be replaced.

| Item | Template value |
|---|---|
| Number of turns, inner radius, radial pitch | 26 turns, 25 mm, 2.5 mm |
| Turn cross-section (width × height) | 2.3 × 3.0 mm |
| Litz: number of strands, strand diameter | 300 × 0.1 mm |
| Ferrite: number of bars, size, ferrite grade, position | 30% of the circumference, 5 mm thick, 2 mm below the coil |
| Distance from coil top to pan bottom (spacer plus glass) | 7 mm |
| Pans we will test with: material, diameter, base thickness | see `coils/utensils.json` |

Then, on the first coil: an **LCR-meter measurement** of L and R at 20 to 50 kHz, with no pan and with each test pan. Those measurements are what move this model from "validated against exact solutions" to "validated against our hardware". In particular they pin down the effective permeability of the steel.

## Limits

- **Linear materials.** Steel is represented by one effective permeability; saturation is not modelled. The permeability sweep shows how much this matters.
- **Round and centred only.** An off-centre or oval pan needs a 3-D model. Elmer can do it (planned), but it is much heavier.
- **Fixed temperature.** Pan and coil resistivity are entered for one temperature.
- **Ferrite.** Bars are smeared into a layer with direction-dependent permeability, and ferrite core loss is not included (small at 27 kHz).
- **Litz proximity loss** uses a formula valid while the strand diameter is well below copper's skin depth (0.1 mm against 0.46 mm at 27 kHz: valid).

## Files

- `magnetics/fem/axifem.py`: the solver
- `magnetics/fem/analytic.py`: exact reference solutions
- `magnetics/fem/validate.py`, `magnetics/fem/validation.json`: the validation and its results
- `magnetics/fem/coil_model.py`: coil and vessel model, utensil sweep, result file
- `magnetics/coils/`: coil and utensil inputs, template coil result
- `magnetics/elmer/`: Docker image, cross-check script, `cross_check.json`
- `workbench/engine/coilfem.js`, `workbench/app.js`, `workbench/engine/system.js`: loading the result, the checks, the tab panel
- `workbench/tests/harness.js`: `--fem`, `--apply` and `--vessel` options
