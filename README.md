# Power Electronics Design Pipeline

From engineer-entered values to a prototype: system analysis, magnetics, schematic, parts, PCB, bring-up.

## Stages

| Stage | Folder | Tooling | Status |
|---|---|---|---|
| 1. System design and checks | `workbench/` | Browser workbench (open `workbench/index.html`) | In use, models Draft |
| 2. Magnetics (transformers, inductors, induction coil) | `magnetics/` | OpenMagnetics (`workbench/runner/om_runner.py`), FEM (FEMM or Elmer) for the work coil | Planned |
| 3. Component selection | `parts/` | Local script against DigiKey / Mouser / LCSC APIs (keys stay local, never committed) | Planned |
| 4. Schematic, PCB, Gerbers, BOM | `hardware/kicad/` | KiCad, `kicad-cli` for ERC, DRC, Gerber and BOM export | Planned |
| 5. Bring-up and tests | `bringup/` | Bring-up document generated from the models; measured results fed back | Planned |

Each stage opens only when the one before passes, as in the workbench's stage list.

## Studies

Snapshots of workbench studies live in `docs/studies/`.

## Safety

Anything powered from the mains is handled by a named engineer, on an isolation transformer with current-limited start-up. The pipeline proposes; people sign off.
