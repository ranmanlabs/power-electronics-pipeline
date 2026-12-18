# Bring-up and tests

The plan for each board is **generated from its design**, so the expected values move whenever the design moves. Measured results are checked against the same model, and the check works out what to change in the design.

## Auxiliary flyback (`aux-flyback/`)

| File | What |
|---|---|
| `plan.py` | The model, the plan and the check (standard-library Python) |
| `BRINGUP.md` | The bring-up document: safety, equipment, 46 tests in 5 stages, each with an expected value, a pass window and where the number comes from |
| `results-template.csv` | One row per test. Copy it for each board and fill in `value` |
| `expected.json` | The plan in machine-readable form |
| `examples/EXAMPLE-invented-values.*` | A worked example with **invented values**, showing what the check and its report look like. These are not measurements |

```
python3 bringup/aux-flyback/plan.py doc                                    # regenerate (make.sh does this too)
python3 bringup/aux-flyback/plan.py check bringup/aux-flyback/results/<board>.csv
```

The check writes two files next to the results:
- `<board>.report.md`: every test marked pass, warn, fail, recorded or missing, plus what the results say about the design;
- `<board>.feedback.json`: the proposed changes, for example `t1.gap_mm`, `design.R5`, `design.R6`, `design.R13`, `study.p.llkPct` and `study.p.eta`.

An engineer applies the changes in the study or design files and reruns `hardware/kicad/aux-flyback/make.sh`. The board, the BOM and this plan then follow.

The stages are:

| Stage | What runs |
|---|---|
| 0 | Unpowered: T1 checked on the bench, resistance checks on the board |
| 1 | Controller alone, on a bench supply below 20 V |
| 2 | 150 V bus from an isolated, current-limited supply. Full load is already possible here |
| 3 | Full bus: 242 V (before the PFC runs), then 300, 400 and 450 V |
| 4 | Heat: one hour at 450 V, full load |

Move to the next stage only when every test in this one passes, or when the engineer signs a written deviation.

Tests: `uv run --no-project --with pytest python -m pytest bringup/tests -q`
