# Golden rules: every design value needs evidence that agrees

**Date:** 2026-12-22
**For:** everyone who chooses or reviews a design value; Aman and Vaidahi for the open items below

## What changed, in short

- A design value now counts as **accepted** only when at least two different kinds of evidence agree on it and nothing speaks against it.
- Claude Code follows this through a new skill, `golden-rules`. When the values are settled, it walks the engineer through the design one step at a time, with the argument for each value.
- The coil can now be sent to **FEMM 5**, and OpenMagnetics can be run and read back from the command line.
- First result for the 2 kW heater, on 14 values: **3 accepted, 7 open, 4 in conflict.** The design is not ready for a final walkthrough.

## 1. What was missing before

The workbench checked each value, but nothing recorded why a value was believed or where it came from. Placeholders and remembered limits looked the same as checked values. The OpenMagnetics job for this study had never been run.

## 2. The rules

| Kind of evidence | Example |
|---|---|
| Industry norm | A practice stated in a source we have read |
| Reference design | A maker's board, with page or table |
| Standard or datasheet | A clause or table we have read |
| Our calculation | A workbench check on this study |
| Field solver | Our FEM, FEMM 5 or OpenMagnetics |
| Measurement | Bench results, once there is hardware |

- **Accepted:** two different kinds support it, including a field solver where the item needs one.
- **Conflict:** any evidence speaks against it. Only the named owner can settle that.
- **Never enough:** figures from memory, template parts and placeholders.

Our own numbers are read from the study each time, so the record cannot go out of date unnoticed. Accepted is not sign-off: "Confirmed by" stays empty for the owner.

## 3. What it found on the 2 kW heater

**In conflict**

| Value | Now | Against it | Owner |
|---|---|---|---|
| PFC inductance per phase | 518 µH | OpenMagnetics proposes 194 µH. Its ripple agrees with our formula within 0.3% at the same inductance, but 194 µH would give 7.9 A of ripple at our worst case, against our 3.0 A target | Aman |
| Auxiliary transformer inductance | 2.48 mH | OpenMagnetics proposes 6.95 mH. The currents agree within 1.3% at the same inductance; the choice differs | Aman |
| Varistor clamp voltage | 420 V | A 320 V ac varistor clamps at about 830 V (known before) | Aman |
| X-capacitor discharge | 230 kΩ, 10 s allowed | IEC 60335-1 is remembered as 1 s (known before; the clause still has to be read) | Aman |

**Open:** the coil's inductance and reflected resistance and the resonant capacitor (no drawing of our coil, Vaidahi); Y capacitance, PFC frequency, transformer peak flux (311 mT against a 312 mT limit, needs a field model) and the heatsink (Aman).

**Accepted:** the 400 V link and the bulk capacitance, both against TI's 3.3 kW totem-pole PFC (TIDUD61E), and the 650 V switch class, against Infineon's 2 kW induction-heating board (EVAL_2KW_SiC_IH).

No design value was changed.

## 4. FEMM 5

`magnetics/femm/bundle.py make` writes one script with every utensil case, from the same geometry as our own FEM. FEMM 5 runs it on macOS, Windows or Linux. `bundle.py read` takes the result back:
- it refuses a result made from a different coil;
- it refuses the result if FEMM misses a case with an exact textbook answer by more than 2%;
- it reports any case where FEMM and our FEM differ by more than 5%.

**The job has not been run in FEMM itself**, because FEMM 5 is not installed on the machine it was written on. The commands follow the FEMM 5 manual, and the drawing and the result reader are tested with a stand-in.

## 5. How to check

```
python3 evidence/evidence.py check evidence/induction-heater-2026-12-18.json
python3 evidence/evidence.py walk evidence/induction-heater-2026-12-18.json --step 1
uv run --no-project --with pytest python -m pytest evidence/tests -q
cd magnetics && uv run --with pytest python -m pytest femm -q
```

`check` ends with an error code while anything is open or in conflict. That is intended.

## Still open

1. The conflicts and open items in section 3.
2. The first real FEMM 5 run.
3. **The record covers 14 values, not the whole design.** Clearances, the EMI chokes, the inrush limiter, the gate drive and the switch currents still need items.
4. There is no FEMM job yet for gapped cores (T1 and the PFC chokes).
5. FEMM and OpenMagnetics results reach the evidence record, but FEMM results do not yet show in the workbench page.
