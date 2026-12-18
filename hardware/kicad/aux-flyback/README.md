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
| `gen_fp.py` → `aux-flyback.pretty/` | T1 footprint on the TDK EF20 former, from TDK's drawing; project library in `fp-lib-table` |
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
fabrication outputs, and stops at the first failure. Needs KiCad 10 (its bundled Python has `pcbnew`), python3 and uv.

The build is repeatable. The schematic, board and footprint get fixed internal IDs, so rebuilding an unchanged design rewrites
the same files and `git diff` shows only real changes. The scripts seed KiCad's ID generator, and `make.sh` sets
`PYTHONHASHSEED=0`. The exported Gerbers, drill files, PDFs and reports still carry the date they were made.

Change values in `design.py`, not in the schematic: regenerating overwrites hand edits. Once the design is
frozen, the schematic can be tidied by hand and this generator retired.
