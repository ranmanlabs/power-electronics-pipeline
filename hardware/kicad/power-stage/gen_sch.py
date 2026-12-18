"""Writes power-stage.kicad_sch from design.json with the aux board's generator (hardware/kicad/aux-flyback/gen_sch.py).

Parts are laid out on an A1 sheet in the order design.py lists them, which is the signal order (mains input, filter,
inrush, PFC, drivers and switches, capacitors, resonant tank, sensing, connectors), each with short wires and net labels.
Connectivity is exact; the drawing is for checking and can be tidied by hand once the design is frozen.

  python3 gen_sch.py [--symbols <KiCad symbols dir>]
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "aux-flyback"))
import gen_sch as G  # noqa: E402

COLS, DX, DY, X0, Y0 = 15, 50.8, 38.1, 30.48, 40.64
BIG = ("Driver_FET:", "Sensor_Current:ACS733", "Connector_Generic:Conn_02x13")  # tall symbols: a cell of their own and a blank row under them


def layout(parts):
    place, col, row, big_rows = {}, 0, 0, set()
    for p in parts:
        if row in big_rows:
            row += 1
        place[p["ref"]] = (G.snap(X0 + col * DX), G.snap(Y0 + row * DY + (DY / 2 if p["symbol"].startswith(BIG) else 0)))
        if p["symbol"].startswith(BIG):
            big_rows.add(row + 1)
        col += 1
        if col == COLS:
            col, row = 0, row + 1
    return place, row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--symbols")
    a = ap.parse_args()
    symdir = Path(a.symbols) if a.symbols else next((d for d in G.SYMDIRS if d.exists()), None)
    design = json.loads((HERE / "design.json").read_text())
    place, rows = layout(design["parts"])
    G.NAME, G.PLACE, G.PAPER = "power-stage", place, "A1"
    G.LABEL_AT = {p["ref"]: ((-7.62, -16.51), (5.08, 16.51)) for p in design["parts"] if p["symbol"].startswith(BIG)}
    G.TITLE = "Power stage: EMI filter, totem-pole PFC, half-bridge resonant inverter (2 kW induction heater)"
    G.COMMENTS = ("Generated from hardware/kicad/power-stage/design.json; values and reasons in design.json",
                  "NOT ISOLATED: every node, the 5 V and 18 V rails included, is at mains potential")
    # nets driven only from connectors, and the high-side driver supplies, which their bootstrap capacitors drive
    G.FLAGS = ("BUS-", "BUS+", "V18", "V5", "PE", "L_IN", "N_IN") + tuple(f"BST_{n}" for n in ("PFCA", "PFCB", "SLOW", "INV")) + ("SW_A", "SW_B", "AC_N", "HB_SW")
    y = G.snap(Y0 + (rows + 2) * DY)
    G.FLAG_AT, G.NOTES_AT = (X0, y), (X0, G.snap(y + 25.4))
    sch, missing, unused = G.build(design, G.Libs(symdir))
    (HERE / "power-stage.kicad_sch").write_text(G.dump(sch) + "\n")
    pro = HERE / "power-stage.kicad_pro"
    if not pro.exists():
        pro.write_text(json.dumps({"meta": {"filename": "power-stage.kicad_pro", "version": 1}, "sheets": [["", ""]]}, indent=2))
    print(f"Wrote power-stage.kicad_sch with {len(design['parts'])} parts and {len(design['nets'])} nets.")
    for m in missing:
        print("  open pin (no-connect marked):", m)
    for u in unused:
        print("  WARNING: design names a pin the symbol does not have:", u)


if __name__ == "__main__":
    main()
