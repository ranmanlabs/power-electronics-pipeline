# Auxiliary flyback board (18 V, non-isolated)

Generated schematic for the auxiliary supply. Values come from the workbench study, each with its reason;
the change note `docs/changes/2026-12-18-aux-flyback-schematic.md` explains the circuit and what is still open.

| File | What |
|---|---|
| `study-aux.json` | Flyback inputs and results exported from the study (`node tests/harness.js --aux …` in `workbench/`) |
| `design.py` → `design.json` | Component values, footprints, the reason for each value, and the nets |
| `gen_sch.py` → `aux-flyback.kicad_sch` | Schematic built from `design.json` with KiCad's own library symbols |
| `check_netlist.py` | Exports KiCad's netlist and checks it matches `design.json` net for net |
| `aux-flyback.pdf` | The schematic as PDF, for review |

## Regenerate

```
cd workbench && node tests/harness.js --aux ../hardware/kicad/aux-flyback/study-aux.json && cd ..
cd hardware/kicad/aux-flyback
python3 design.py
python3 gen_sch.py --controller Regulator_Controller:UC3844_SOIC8
kicad-cli sch erc --severity-error aux-flyback.kicad_sch
python3 check_netlist.py
kicad-cli sch export pdf -o aux-flyback.pdf aux-flyback.kicad_sch
```

Change values in `design.py`, not in the schematic: regenerating overwrites hand edits. Once the design is
frozen, the schematic can be tidied by hand and this generator retired.
