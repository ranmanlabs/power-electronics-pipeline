#!/usr/bin/env bash
# Rebuilds the auxiliary flyback from design.py to the checked board and fabrication outputs.
#   ./make.sh        (KiCad is found by tools/kicad-env.sh; set KICAD_DIR if it is installed elsewhere)
# Needs KiCad 10, Python 3.10+, uv and node: see SETUP.md at the top of the repo (tools/check-setup.sh checks them).
set -e
set -o pipefail
cd "$(dirname "$0")"
[ -n "$1" ] && KICAD_DIR="$1"  # optional: KiCad's install folder (see tools/kicad-env.sh)
. ../../../tools/kicad-env.sh
kicad_env_check
PY="$KICAD_PY"
CLI="$KICAD_CLI"
quiet() { grep -v -e "assert" -e "Fontconfig" -e "^$" || true; }

echo "== transformer, design and schematic"
$PY3 ../../../magnetics/flyback/t1.py | head -1
$PY3 design.py > /dev/null
$PY3 bom.py req  # purchasing requirements; the live search (parts/select_parts.py) and bom.py apply are run by hand
$PY3 gen_sch.py --symbols "$KICAD_SYMBOLS"
$PY3 check_netlist.py --cli "$CLI"
"$CLI" sch erc --severity-error --exit-code-violations -o out/erc.rpt aux-flyback.kicad_sch 2>&1 | quiet
"$CLI" sch export pdf -o aux-flyback.pdf aux-flyback.kicad_sch 2>&1 | quiet

echo "== placement, routing, board"
"$PY" gen_fp.py 2>&1 | quiet
"$PY" place.py --footprints "$KICAD_FOOTPRINTS" --cli "$CLI" 2>&1 | quiet
uv run --no-project --with numpy python route.py | tail -1
"$PY" build_pcb.py 2>&1 | quiet
"$CLI" pcb drc --severity-all --schematic-parity --refill-zones --save-board -o out/drc.rpt aux-flyback.kicad_pcb 2>&1 | quiet
$PY3 drc_summary.py out/drc.rpt

echo "== fabrication outputs"
$PY3 fab.py --cli "$CLI"
uv run --no-project --with matplotlib python plot_geom.py out/layout-preview.png

echo "== bring-up plan"
$PY3 ../../../bringup/aux-flyback/plan.py doc
