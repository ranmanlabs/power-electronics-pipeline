# Magnetics

Field models for the magnetic parts. What the work-coil model is, how it was validated and what it found: `docs/changes/2026-12-18-coil-field-model.md`.

| Folder | What |
|---|---|
| `fem/` | Axisymmetric eddy-current FEM (`axifem.py`), exact reference solutions (`analytic.py`), validation (`validate.py`), coil and vessel model (`coil_model.py`) |
| `coils/` | Coil and utensil input files, and the results the workbench loads (`*.result.json`) |
| `femm/` | The same coil and vessel as a job for FEMM 5, and the check of its results against our FEM (`bundle.py`) |
| `elmer/` | Elmer FEM in Docker for independent cross-checks (`Dockerfile`, `cross_check.py`, `cross_check.json`) |

The PFC inductors go through OpenMagnetics: `workbench/runner/om_runner.py`.

`flyback/t1.py` designs the auxiliary flyback transformer T1 from the workbench result and the makers' data (TDK core,
former and material datasheets): gap and turns, winding build, Dowell copper loss, iGSE core loss, leakage and
temperature rise, with pass/fail checks. It writes `flyback/t1.json` (read by the KiCad design) and
`flyback/T1-winding-spec.md` for the winder. See `docs/changes/2026-12-18-aux-flyback-transformer.md`.

## Setup (once)

```
cd magnetics
uv sync
```

## Run

```
uv run python fem/coil_model.py coils/template-2kW-hob.json coils/utensils.json --f 27000   # writes coils/template-2kW-hob.result.json
uv run python fem/validate.py                                                              # FEM against exact solutions
```

Elmer cross-check (needs Docker; on Apple Silicon the image runs under Rosetta):

```
docker build --platform linux/amd64 -t workbench-elmer:latest elmer
uv run python elmer/cross_check.py
```
