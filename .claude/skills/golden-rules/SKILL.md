---
name: golden-rules
description: The golden rules for every design value in this repo. Use whenever a component, rating, frequency, inductance, clearance or other design value is chosen, changed, questioned or reviewed; when FEM, FEMM 5 or OpenMagnetics results are needed or come back; and when someone asks why a value was chosen, whether a design is ready, or to be walked through a design.
---

# Golden rules

**No value is accepted because a tool or a person produced it. It is accepted because independent kinds of evidence agree on it, and we can show the argument.**

## 1. Where a value may come from

| Kind | In the record | Counts when |
|---|---|---|
| Established industry norm | `norm` | A source that states it was opened and read |
| Reference design | `reference_design` | The maker's document was read; page or table given; its conditions compared with ours |
| Reference or standard, including datasheets | `standard` | The clause or table was read, in the edition that applies |
| Our own computation | `calculation` | The workbench or a script was run on this study |
| Field computation | `field` | Our FEM, FEMM 5 or OpenMagnetics was run on this part |
| Bench measurement, once hardware exists | `measurement` | The result file is in the repo |

## 2. When a value is accepted

`evidence/evidence.py` applies this. Never work around it or loosen a tolerance to get a pass.

- **ACCEPTED:** at least two different kinds support it, every kind the item `needs` is there, and nothing speaks against it.
- **OPEN:** something is missing.
- **CONFLICT:** something speaks against it. Show both sides and explain the difference. Only the owner settles it.

What never supports a value:
- **Memory.** Mark it `recalled` until the source has been read. This includes clause numbers and "typical" ranges you are sure of.
- **Templates and placeholders,** however well the solvers agree on them.
- **The same model twice.** Two checks from the workbench are one kind.

A recalled limit still counts *against* a value: a possible breach is worth stopping for.

## 3. Run the models; go to FEM when formulas are not enough

Run the analytic models first. Set `needs: ["field"]` when the answer depends on field shape: coils and anything near them, gapped cores, fringing, proximity loss, saturation close to the limit. Then run the job, bring the result back and check the record again:

| Part | Make the job | Run | Bring it back |
|---|---|---|---|
| Coil and vessel, our FEM | coil file in `magnetics/coils/` | in `magnetics/`: `uv run python fem/coil_model.py coils/<coil>.json coils/utensils.json --f <Hz>` | the result file; load it with `harness.js --fem <file> --apply` or on the inverter tab |
| Coil and vessel, FEMM 5 | in `magnetics/`: `uv run python femm/bundle.py make coils/<coil>.json coils/utensils.json --f <Hz>` | in the job folder: `femm_headless -run femm_job.py` | `uv run python femm/bundle.py read <job folder>/femm_result.json` |
| Transformer and PFC choke, OpenMagnetics | `node workbench/tests/harness.js <study> --om-job <job.json>` | `uv run --no-project --with PyOpenMagnetics python workbench/runner/om_runner.py <job.json> -o <study>.om-result.json` (about 2 minutes) | set `openmagnetics` in the record |

- If a solver is not installed, say so, make the job and give the engineer the command. Ask before installing. Never estimate what a solver would have said.
- There is no FEMM job for gapped cores yet. Values that need one stay OPEN.
- When a result changes an input, change the study, run everything that depends on it again, and repeat until the values settle. The coil sets the frequency, and the frequency sets the coil's resistance.

## 4. Keep the record

One file per study: `evidence/<study>.json`. Copy the shape of `evidence/induction-heater-2026-12-18.json`.

- Add or update the item in the same change that chooses or changes the value.
- `argument`: two or three plain sentences on why this value and what limits it on each side.
- Our own numbers are references (`from`), read live. Only figures from outside sources are typed in, with `source`, `where` and `url`.
- `to_accept`: the next action that would settle it.
- **Never fill in `resolved` or `confirmed_by`.** Those belong to the named owner. Fill them only when that person gives you the decision, in their words.

```
python3 evidence/evidence.py check evidence/<study>.json
```

It ends with 0 only when every value is accepted. The record covers only the values listed in it: when you report the count, also name important values that have no item yet.

## 5. When the values are settled, walk the engineer through it

When `check` passes, come back to the engineer without being asked and offer the walkthrough. If they ask earlier, do it, and start with what is still open or in conflict.

1. Run `python3 evidence/evidence.py walk evidence/<study>.json --step 1`.
2. Present **one step at a time** in your own words. For each value say:
   - the value;
   - the argument for it;
   - which kinds of evidence agree, with their numbers;
   - what would make it wrong, and how much margin there is.
3. Stop. Take questions and challenges before the next step. If a challenge holds, reopen the item, rerun the models and say what changed.
4. At the end, list what the owners still have to confirm.

`--out <file>` writes the whole walkthrough as a document.

Accepted means the evidence agrees. It is **not sign-off**: the schematic, the power-stage layout and mains bring-up still need a named engineer, as `CLAUDE.md` says.
