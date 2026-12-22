# Power Electronics Design Pipeline

From engineer-entered values to a prototype: system analysis, magnetics, schematic, parts, PCB, bring-up.

## Stages

| Stage | Folder | Tooling | Status |
|---|---|---|---|
| 1. System design and checks | `workbench/` | Browser workbench (open `workbench/index.html`) | In use, models Draft |
| 2. Magnetics (transformers, inductors, induction coil) | `magnetics/` | OpenMagnetics (`workbench/runner/om_runner.py`) for transformers and inductors; in-house axisymmetric FEM for the work coil, cross-checked with Elmer; `magnetics/flyback/t1.py` for the auxiliary flyback transformer from maker data | Work coil: in use on a template coil, waiting for our coil's drawing. Aux transformer T1: designed, winding sheet ready, samples to wind |
| 3. Component selection | `parts/` | Workbench writes parts requirements; `parts/select_parts.py` searches Digi-Key (Mouser cross-check; LCSC once there is API access), keys stay local | Built and tested offline; waiting for Digi-Key API keys |
| 4. Schematic, PCB, Gerbers, BOM | `hardware/kicad/` | KiCad 10, schematics generated from the study (`hardware/kicad/aux-flyback/`), `kicad-cli` for ERC, netlist check, DRC, Gerbers | Auxiliary flyback: schematic and routed 2-layer board built by `make.sh` (ERC clean, netlist checked, DRC clean with mains clearances by net pair, Gerbers zip); T1 designed (`magnetics/flyback/t1.py`, TDK EF20) and on the board; samples to wind, reviewer sign-off open |
| 5. Bring-up and tests | `bringup/` | Bring-up document generated from the models (`bringup/aux-flyback/plan.py doc`); measured results checked and turned into design changes (`plan.py check`) | Auxiliary flyback: plan (46 tests, 5 stages) and results check built and tested; waiting for the first boards. Power-stage board next |

Each stage opens only when the one before passes, as in the workbench's stage list.

## Why each value was chosen

Every design value needs evidence that agrees: norms, reference designs, standards, our calculations, FEM or OpenMagnetics. The record is in `evidence/<study>.json`; `python3 evidence/evidence.py check <record>` lists what is accepted, open or in conflict, and `walk` goes through the design step by step. Claude Code follows the same rules through the `golden-rules` skill.

## Setting up

- **Installing:** `SETUP.md` covers installing the tools on macOS or Windows.
- **Checking a machine:** `tools/check-setup.sh` lists what is missing.
- **Claude Code:** `CLAUDE.md` holds the house rules for Claude Code on every engineer's machine. It reads that file on its own.

## Studies and changes

- Snapshots of workbench studies: `docs/studies/`
- What changed in the models and why, written for the engineers: `docs/changes/`

## Running the workbench

- In a browser: `python3 -m http.server 8765 --directory workbench`, then open http://localhost:8765
- From the command line (same engine, prints every check and the reference tests): `node workbench/tests/harness.js`

## Safety

Anything powered from the mains is handled by a named engineer, on an isolation transformer with current-limited start-up. The pipeline proposes; people sign off.
