#!/bin/sh
# Rebuilds the power board from the workbench study to the checked schematic and the placed (not yet routed) board.
#   ./make.sh [path to KiCad.app/Contents]      (default: /Applications/KiCad/KiCad.app/Contents)
# Needs KiCad 10 (its Python and kicad-cli), python3 and node (for the workbench).
set -e
set -o pipefail
cd "$(dirname "$0")"
K="${1:-/Applications/KiCad/KiCad.app/Contents}"
PY="$K/Frameworks/Python.framework/Versions/Current/bin/python3"
[ -x "$PY" ] || PY="$K/Frameworks/Python.framework/Versions/3.9/bin/python3"
CLI="$K/MacOS/kicad-cli"
export PYTHONHASHSEED=0  # same iteration order every run, so the seeded IDs land on the same items
quiet() { grep -v -e "assert" -e "Fontconfig" -e "^$" || true; }

echo "== study values, outline and part requirements from the workbench"
node ../../../workbench/tests/harness.js ../../../workbench/tests/studies/induction-heater-2026-12-18.json --power study-power.json > /dev/null

echo "== design and schematic"
python3 design.py
python3 bom.py req  # purchasing requirements; the live search (parts/select_parts.py) and bom.py apply are run by hand
python3 gen_sch.py --symbols "$K/SharedSupport/symbols"
python3 check_netlist.py --cli "$CLI"
"$CLI" sch erc --severity-error --exit-code-violations -o out/erc.rpt power-stage.kicad_sch 2>&1 | quiet
"$CLI" sch export pdf -o power-stage.pdf power-stage.kicad_sch 2>&1 | quiet

echo "== placement on the outline"
python3 gen_fp.py
"$PY" place.py --kicad "$K" 2>&1 | quiet
"$CLI" pcb render --side top --width 1600 --height 1200 -o out/placement-top.png power-stage.unrouted.kicad_pcb > /dev/null 2>&1
echo "wrote out/placement-top.png"
