# Workbench check fixes, 18 December 2026

**For:** Vaidahi (induction heater), Aman (EMI filter and system), Sharat (for awareness)
**Applies to:** the 2 kW induction heater study, and any study that uses the half-bridge inverter or the EMI filter block

## Summary

A review of the workbench found three checks that showed **pass** when the design would not pass, and a reference test that hid a known 12% model error. All four are fixed, along with a gap in the loss table.

The arithmetic was not wrong: the problems were a missing physical effect (the DC voltage on the resonant capacitor), an approximation that was not accurate enough (turn-off current), and pass criteria that were too loose (varistor clamp, discharge time).

**Effect on the heater study:** sections passing drops from **4 of 5** to **2 of 5**. That is the design being reported correctly, not a regression. Three items now need a decision; see "What you need to do" at the end.

| | Before | After |
|---|---|---|
| EMI filter, surge and inrush | pass | **fail** (varistor clamp), check (discharge criterion) |
| Half-bridge inverter | pass | **check** (resonant capacitor voltage) |
| Overall efficiency | 93.36% | 93.32% |
| Reference checks | 23 of 23 pass | 24 of 24 pass, with tighter tolerances |
| Loss table | 134.3 W listed against 142.3 W lost | 143.2 W listed against 143.2 W lost |

---

## 1. Resonant capacitor voltage was missing its DC part

**What was wrong.** The inverter checked the resonant capacitor against `Vc = Ipk / (2π f C)`. That is only the resonant (AC) swing. In a half-bridge the series capacitor blocks DC, so it also sits at half the bus voltage all the time. The real peak is `Vdc/2 + Vc`.

**Why it matters.** The study's capacitor reaches about **580 V** at high bus. The workbench showed 383 V, so it passed against the 520 V derated limit (80% of 650 V). A 650 V capacitor would run at 89% of its rating, or fail if the bus overshoots.

**What changed.**
- The capacitor check now uses `Vdc/2 + resonant swing` at every bus corner.
- New input, **Resonant capacitor arrangement**, on the inverter tab:
  - *one series capacitor* (the default)
  - *split: two capacitors to the rails*, where C is the sum of the two

  Either way, each capacitor sees `Vdc/2` plus the full resonant swing. With split capacitors, each one carries half the rms current.
- The operating-point table shows both parts, e.g. `577 V (200 + 377)`.

**Verified.** Two independent time-domain simulations of the circuit gave capacitor maxima of 560 V (template circuit) and 578 V (study circuit), matching the workbench. A new reference test, *Resonant capacitor peak voltage including its DC level*, checks this to 1%.

---

## 2. Turn-off current was 12% low, and the reference test hid it

**What was wrong.** The inverter used the first-harmonic approximation: it kept only the fundamental of the square-wave drive. That is fine for power, but it underestimates the current at the moment the switch turns off: **22.1 A against 25.0 A** in the study. An earlier time-domain check had already found this. The reference test was then given a **15% tolerance**, so it kept showing a green *Reference-validated* pass despite a known 12% error.

**Why it matters.** Turn-off current sets turn-off loss and the zero-voltage-switching margin. Peak current and capacitor voltage were also slightly off.

**What changed.** The fix is at the root, not in the tolerance. The inverter now calculates the **exact periodic steady state** of the ideal circuit: a square wave from 0 to Vdc driving the series R-L-C, with all harmonics included. The assumptions are unchanged (ideal switches, fixed load resistance), but there is no approximation error left. The Calculations tab shows the first-harmonic figures next to the exact ones for comparison.

| Nominal bus, 400 V | First-harmonic (old) | Exact (new) | Time-domain simulation |
|---|---|---|---|
| Turn-off current | 22.1 A | **25.0 A** | 25.0 A |
| Peak coil current | 27.5 A | **26.9 A** | 26.9 A |
| Capacitor peak, including DC | 377 V (AC only) | **577 V** | 578 V |
| Operating frequency | 26.97 kHz | 26.99 kHz | |
| Turn-off loss | 7.16 W | 8.10 W | |

**Reference tests** against the time-domain simulation now all use a **1% tolerance**: power, peak current, capacitor voltage, turn-off current, and the new capacitor-peak test. All pass. The turn-off current agrees to 0.16%, where it was 12% off before.

Vessel detection and the setpoint table use the same exact model. Their figures move by under 1%.

---

## 3. Varistor clamp voltage of 420 V passed, but no 320 V ac varistor clamps that low

**What was wrong.** The study has a 320 V ac varistor with a clamp voltage of 420 V entered, compared against 80% of the 650 V parts behind it (520 V). Real metal-oxide varistors clamp at about **2.5 to 2.7 times their ac rating** at their rated surge current. For example, a 20 mm 320 V ac disc clamps at about 840 V at 100 A. 420 V is below even the 1 mA turn-on voltage of such a part (about 510 V).

**Why it matters.** With a realistic clamp of about 830 V, a 1 kV surge puts the 650 V parts behind the varistor well beyond their rating. The check passed only because of the input value.

**What changed.** If the entered clamp voltage is below 2.2 times the varistor's ac rating, the check **fails**. It says the value is not credible and shows the typical clamp voltage for that rating. The fix it suggests:
- enter the datasheet clamping voltage at the 8/20 µs surge current, then
- either raise the voltage rating of the downstream parts, or add a second clamp stage after the filter choke (a lower-voltage varistor or a TVS on the bus).

---

## 4. X-capacitor discharge used a criterion looser than the safety standards

**What was wrong.** The discharge check was fixed at **60 V**, and the study had **10 s** entered. The standards that apply:
- **IEC 60335-1, clause 22.5** (household appliances, which covers an induction cooking appliance under IEC 60335-2-6): **34 V within 1 s** across the plug pins after unplugging.
- **IEC 62368-1** (IT and audio/video equipment): **60 V within 2 s**.

**Why it matters.** With 2.6 µF of X capacitance, the 230 kΩ resistor entered takes **1.46 s** to reach 34 V, which fails IEC 60335-1. Under the old settings it showed a comfortable pass.

**What changed.**
- New input, **Discharge voltage** (default 34 V), next to the discharge time. The labels name the value each standard requires.
- A new **check** flags any criterion looser than both standards, such as the study's 10 s.
- The resistor limit now includes the actual discharge time, e.g. "230 kΩ entered; it takes 1.46 s".

For the study, with 34 V and 1 s: the resistor must be at most **157 kΩ**, or about **125 kΩ** with the 0.8 tolerance factor the fix suggests. Alternatively, use an active X-capacitor discharge IC, which also removes the resistor's 0.33 W standing loss.

**Note for saved studies.** Studies saved in a browser before this change get the 34 V default. The discharge time each one has stored is kept, and the new check flags it if it is too long.

---

## 5. The loss table did not add up

**What was wrong.** "Where the losses are" listed 134.3 W, but the mains power minus the output power is 142.3 W. The missing 7.9 W is the power delivered to the auxiliary loads (control, gate drive, fan). It is drawn from the mains but never reaches the workpiece. The overall efficiency was right; only the table was incomplete, so the percentages were slightly off.

**What changed.** The table has a new row, *Auxiliary loads (control, gate drive, fans): consumed, not delivered to the output*. The Calculations tab has a balance row that checks the rows add up to mains minus output. They do, to the watt.

---

## Not changed: open items for the team

These came out of the same review. They need a design decision or data rather than a code fix, so they are listed here and not built in:

1. **EMC standard.** The workbench checks against CISPR 32 (multimedia equipment). An induction cooking appliance is normally tested to CISPR 14-1 (or CISPR 11), which has different requirements below 150 kHz and for magnetic fields. Also, only the PFC ripple is modelled as a noise source; the 23 to 60 kHz inverter and the coil are not. *Owner: Aman.*
2. **PFC headroom.** The 400 V bus is only 8 V above the 391.7 V peak of 277 V ac mains. It passes, but it is marginal once bus ripple and transients are included. Consider a 420 V bus. *Owner: Aman.*
3. **Bulk capacitance and hold-up.** 20 ms hold-up is a power-supply requirement that came with the template. The heater needs 1.13 mF for hold-up or 0.85 mF for ripple, but 4.3 mF is fitted. That drives the 330 J inrush energy and the cost. The hold-up minimum of 290 V is also below the auxiliary flyback's 300 V design minimum. *Decision: Aman and Vaidahi.*
4. **Coil copper loss.** At 75.5 W, more than half of all losses, it rests on a placeholder coil resistance of 0.2 Ω. The efficiency figure mostly reflects that guess. Measuring the coil comes first (next workstream: FEM model of the coil and pan). *Owner: Vaidahi.*
5. **Aluminium pan.** If an aluminium pan is driven at the full-power frequency, the coil current reaches about 77 A peak, above the 50 A switch rating. The hardware over-current trip has to cover this case, not just the lifted-vessel case. *Owner: Vaidahi.*
6. **3.3 V rail.** It runs linearly from 18 V (efficiency 0.18), wasting about 0.9 W. Feeding it from the 5 V rail would save most of that.
7. **Flyback output capacitor.** The ESR placeholder (30 mΩ) uses about 90% of the 100 mV ripple budget, so the capacitance result swings a lot with small ESR changes. 100 mV is also tight for an 18 V gate-drive rail.
8. **Earth-leakage limit.** 5 mA is entered, but IEC 60335-1 allows about 1.5 mA for a 2 kW stationary Class I heating appliance. The design passes at 0.46 mA, but the limit should be corrected.

---

## What you need to do

| Who | Action | Tab |
|---|---|---|
| Aman | Enter the varistor's datasheet clamping voltage; if it is above 520 V, choose higher-rated downstream parts or add a second clamp stage | EMI filter, surge and inrush |
| Aman | Set the discharge criterion to 34 V and 1 s (IEC 60335-1), then choose a discharge resistor of at most about 125 kΩ or an active discharge IC | EMI filter, surge and inrush |
| Vaidahi | Choose the resonant-capacitor arrangement and a capacitor rated for at least 580 V peak (about 725 V or more at 80% derating). Check the capacitor's AC voltage rating at 27 kHz as well as its DC rating | Half-bridge inverter |

---

## How to check these results yourself

The engine runs outside the browser, so results can be reproduced and compared before and after any change:

```
node workbench/tests/harness.js
```

It loads the heater study (`workbench/tests/studies/induction-heater-2026-12-18.json`, reconstructed from the 18 December snapshot), prints every block's checks and the loss balance, and runs all reference checks.

To view the page, serve the folder with `python3 -m http.server 8765 --directory workbench` and open http://localhost:8765. Opening `index.html` straight from disk also works in a normal browser.

## Files changed

- `workbench/engine/hbres.js`: exact steady-state solution, capacitor DC level, capacitor arrangement, coil voltage including the load resistance
- `workbench/engine/emi.js`: discharge voltage input, standards check, varistor clamp credibility check
- `workbench/engine/reference.js`: tolerances tightened to 1%, new capacitor-peak test, discharge identity uses the new input
- `workbench/engine/system.js`: auxiliary loads in the loss list, updated deferral text
- `workbench/engine/calcs.js`: equations and values shown for all of the above, loss-balance row
- `workbench/app.js`: new inputs, table column and notes
- `workbench/tests/`: new command-line harness and the study fixture
