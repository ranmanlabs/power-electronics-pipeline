#!/bin/sh
# Rebuilds the auxiliary flyback from design.py to the checked board and fabrication outputs.
#   ./make.sh [path to KiCad.app/Contents]      (default: /Applications/KiCad/KiCad.app/Contents)
# Needs KiCad 10 (its Python and kicad-cli), python3, and uv (for the router's numpy).
set -e
set -o pipefail
cd "$(dirname "$0")"
K="${1:-/Applications/KiCad/KiCad.app/Contents}"
PY="$K/Frameworks/Python.framework/Versions/Current/bin/python3"
[ -x "$PY" ] || PY="$K/Frameworks/Python.framework/Versions/3.9/bin/python3"
CLI="$K/MacOS/kicad-cli"
export PYTHONHASHSEED=0  # same iteration order every run, so the seeded IDs land on the same items
quiet() { grep -v -e "assert" -e "Fontconfig" -e "^$" || true; }

echo "== transformer, design and schematic"
python3 ../../../magnetics/flyback/t1.py | head -1
python3 design.py > /dev/null
python3 bom.py req  # purchasing requirements; the live search (parts/select_parts.py) and bom.py apply are run by hand
python3 gen_sch.py --symbols "$K/SharedSupport/symbols"
python3 check_netlist.py --cli "$CLI"
"$CLI" sch erc --severity-error --exit-code-violations -o out/erc.rpt aux-flyback.kicad_sch 2>&1 | quiet
"$CLI" sch export pdf -o aux-flyback.pdf aux-flyback.kicad_sch 2>&1 | quiet

echo "== placement, routing, board"
"$PY" gen_fp.py 2>&1 | quiet
"$PY" place.py --kicad "$K" 2>&1 | quiet
uv run --no-project --with numpy python route.py | tail -1
"$PY" build_pcb.py 2>&1 | quiet
"$CLI" pcb drc --severity-all --schematic-parity --refill-zones --save-board -o out/drc.rpt aux-flyback.kicad_pcb 2>&1 | quiet
python3 drc_summary.py out/drc.rpt

echo "== fabrication outputs"
python3 fab.py --cli "$CLI"
uv run --no-project --with matplotlib python plot_geom.py out/layout-preview.png

echo "== bring-up plan"
python3 ../../../bringup/aux-flyback/plan.py doc
