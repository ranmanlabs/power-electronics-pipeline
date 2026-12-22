# Auxiliary flyback board (18 V, non-isolated)

Generated schematic and PCB for the auxiliary supply. Values come from the workbench study, each with its reason;
the change note `docs/changes/2026-12-18-aux-flyback-schematic.md` explains the circuit and what is still open.

| File | What |
|---|---|
| `study-aux.json` | Flyback inputs and results exported from the study (`node tests/harness.js --aux …` in `workbench/`) |
| `design.py` → `design.json` | Component values, footprints, the reason for each value, and the nets |
| `gen_sch.py` → `aux-flyback.kicad_sch` | Schematic built from `design.json` with KiCad's own library symbols |
| `check_netlist.py` | Exports KiCad's netlist and checks it matches `design.json` net for net |
| `aux-flyback.pdf` | The schematic as PDF, for review |
| `../../../magnetics/flyback/t1.py` → `t1.json` | T1 transformer design (core, gap, turns, winding sheet); read by `design.py` |
| `gen_fp.py` → `aux-flyback.pretty/` | Footprints KiCad lacks: T1 on the TDK EF20 former, and J1, the Würth 691404910002B 600 V terminal block, each from the maker's drawing; project library in `fp-lib-table` |
| `bom.py` | Purchasing requirements for every part (value, ratings, the package its footprint accepts) and, after the Digi-Key search, `chosen-parts.json` |
| `chosen-parts.json` | The part chosen for each position: manufacturer, part number, Digi-Key number, datasheet, what to check, `approved_by` (empty until an engineer signs) |
| `hvrules.py` | Peak voltage of each net and the clearance for each pair of nets (IPC-2221B B2), used by the router and by DRC |
| `place.py` → board (unrouted) | Footprints placed by function, linked to the schematic through KiCad's netlist |
| `route.py` → `routes.json` | Two-layer grid router that keeps the pair clearances |
| `build_pcb.py` → `aux-flyback.kicad_pcb`, `aux-flyback.kicad_dru` | Tracks, vias, BUS- pours and the design rules |
| `drc_summary.py` | Passes the DRC report only if what is left is on the reviewed list |
| `fab.py` → `out/` | Gerbers, drill, BOM, pick-and-place, zip and renders |
| `plot_geom.py` | Placement and routing preview by net |

The layout and its review points are explained in `docs/changes/2026-12-18-aux-flyback-layout.md`.

## Regenerate

```
cd workbench && node tests/harness.js --aux ../hardware/kicad/aux-flyback/study-aux.json && cd ..
hardware/kicad/aux-flyback/make.sh      # or: make.sh <path to KiCad.app/Contents>
```

`make.sh` runs design, schematic, ERC, netlist check, placement, routing, board, DRC with zone refill and the
fabrication outputs, and stops at the first failure. Needs KiCad 10 (its bundled Python has `pcbnew`), Python and uv: see `SETUP.md`; `tools/kicad-env.sh` finds KiCad on macOS, Windows and Linux.

The build is repeatable. The schematic, board and footprint get fixed internal IDs, so rebuilding an unchanged design rewrites
the same files and `git diff` shows only real changes. The scripts seed KiCad's ID generator, and `make.sh` sets
`PYTHONHASHSEED=0`. The exported Gerbers, drill files, PDFs and reports still carry the date they were made.

## Parts

```
python3 hardware/kicad/aux-flyback/bom.py req                                   # make.sh does this
cd parts && uv run python select_parts.py requirements/aux-flyback.parts.json   # live Digi-Key search (keys in parts/.env)
cd .. && python3 hardware/kicad/aux-flyback/bom.py apply && hardware/kicad/aux-flyback/make.sh
```

A part is proposed only if it meets its ratings, fits its footprint, is in stock for 5 boards and is sold in small
quantities (no full reels). `apply` keeps a part whose `approved_by` is filled in and notes a newer proposal beside it.
The schematic, the fabrication BOM (`out/fab/aux-flyback-bom.csv`) and the bring-up plan (switch voltage limit) follow
`chosen-parts.json`. The full purchasing list, with T1's core, former and clips, is `parts/out/aux-flyback.bom.csv`.

Change values in `design.py`, not in the schematic: regenerating overwrites hand edits. Once the design is
frozen, the schematic can be tidied by hand and this generator retired.
