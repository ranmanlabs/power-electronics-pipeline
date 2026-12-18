# Power board (draft): EMI filter, inrush, totem-pole PFC, half-bridge resonant inverter

**DRAFT. Not for ordering.** The schematic and the layout both need sign-off by a named engineer. Mains bring-up needs sign-off too. The board is **not isolated**: BUS- is the rectified mains, not earth.

One of the three boards (decided 2026-12-18):
- **This board:** everything at mains or bus potential that carries power.
- **The aux flyback** (`../aux-flyback`): supplies 18 V and 5 V through J3 and J4.
- **The control board** (not started): connects through the 26-way ribbon J5. It drives PWM, the driver enable and the relay, and reads the three currents and three voltages, the over-current flag and the heatsink NTC.

## Rebuild

```
./make.sh            # needs KiCad 10, python3 and node
```

Each run goes through these steps, and none of them uses a hand-typed number:
1. Takes the study values, the board outline and edges, the heatsink keep-out and the part requirements from the workbench study (`study-power.json`, from `harness.js --power`).
2. Writes the circuit (`design.py` → `design.json`).
3. Writes the purchasing requirements.
4. Writes the schematic, then checks the netlist against the design and runs ERC (errors only).
5. Generates the in-house magnetics footprints.
6. Places the board and checks it for courtyard overlaps, parts off the board, and parts under the heatsink.

The output is repeatable: the same inputs give a byte-identical board.

The live parts search is run by hand, because it needs the Digi-Key key in `parts/.env`:
```
cd ../../../parts && uv run python select_parts.py requirements/power-stage.parts.json
cd ../hardware/kicad/power-stage && python3 bom.py apply && ./make.sh
```

## Files

| File | What it is |
|---|---|
| `design.py` | The circuit: every part with its value, footprint and reason, from the study. Chosen part numbers are merged in from `chosen-parts.json`. |
| `bom.py` | Purchasing requirements per position (`req`) and taking the search's choice (`apply`). |
| `gen_sch.py`, `check_netlist.py` | Schematic (A1, one label per pin) and the netlist-against-design check. They reuse the aux board's scripts. |
| `gen_fp.py` | `power-stage.pretty`: placeholder footprints for the in-house toroids L1/L2 (40 mm), L3 (40 mm, 4 pins) and L10/L11 (47 mm). |
| `place.py` | Placement on the outline from the study. It reuses the aux board's placement and its checks. |
| `power-stage.unrouted.kicad_pcb`, `geometry.json` | The placed board, and its pads, courtyards and heatsink keep-out for the router. Not committed: `make.sh` writes them, identically each time. |
| `out/placement-top.png` | Top view of the placement. |

## Status

- **Done:**
  - schematic: ERC clean, netlist matches the design;
  - parts: 37 of 43 purchasing lines meet every catalogued requirement, and the other 6 are proposed with a datasheet check listed;
  - placement: 133 footprints on 250 × 180 mm, no overlaps, heatsink clear.
- **Not done:**
  - **Routing.** On this board most power connections will be copper pours, drawn and checked by hand rather than auto-routed.
  - **Clearance rules** for 400 V and mains.
  - **DRC, Gerbers and the bring-up plan.**

See `docs/changes/2026-12-18-power-stage-board.md` for the decisions, the substitutions and the open items.
