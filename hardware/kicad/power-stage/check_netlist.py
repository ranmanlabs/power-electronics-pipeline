"""Checks the power board's schematic netlist against design.json (the aux board's check, pointed at this board)."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "aux-flyback"))
import check_netlist as C  # noqa: E402

C.HERE, C.SCH = HERE, "power-stage.kicad_sch"
if __name__ == "__main__":
    C.main()
