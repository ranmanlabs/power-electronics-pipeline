#!/usr/bin/env bash
# Rebuilds the power board from the workbench study: checked schematic, placement, routing, design-rule and width checks.
#   ./make.sh        (KiCad is found by tools/kicad-env.sh; set KICAD_DIR if it is installed elsewhere)
#   STUDY=<study.json> ./make.sh    builds from another workbench study (exported from the workbench's Study tab)
# Needs KiCad 10, Python 3.10+, uv and node: see SETUP.md at the top of the repo (tools/check-setup.sh checks them).
set -e
set -o pipefail
cd "$(dirname "$0")"
[ -n "$1" ] && KICAD_DIR="$1"  # optional: KiCad's install folder (see tools/kicad-env.sh)
. ../../../tools/kicad-env.sh
kicad_env_check
STUDY="${STUDY:-../../../workbench/tests/studies/induction-heater-2026-12-18.json}"
case "$STUDY" in /*|?:*) ;; *) [ -f "$STUDY" ] || STUDY="$OLDPWD/$STUDY" ;; esac  # a path given from where make.sh was started
echo "study: $STUDY"
PY="$KICAD_PY"
CLI="$KICAD_CLI"
quiet() { grep -v -e "assert" -e "Fontconfig" -e "^$" || true; }

echo "== study values, outline and part requirements from the workbench"
node ../../../workbench/tests/harness.js "$STUDY" --power study-power.json > /dev/null

echo "== design and schematic"
$PY3 design.py
$PY3 bom.py req  # purchasing requirements; the live search (parts/select_parts.py) and bom.py apply are run by hand
$PY3 gen_sch.py --symbols "$KICAD_SYMBOLS"
$PY3 check_netlist.py --cli "$CLI"
"$CLI" sch erc --severity-error --exit-code-violations -o out/erc.rpt power-stage.kicad_sch 2>&1 | quiet
"$CLI" sch export pdf -o power-stage.pdf power-stage.kicad_sch 2>&1 | quiet

echo "== placement on the outline"
$PY3 gen_fp.py
"$PY" place.py --footprints "$KICAD_FOOTPRINTS" --cli "$CLI" 2>&1 | quiet
"$CLI" pcb render --side top --width 1600 --height 1200 -o out/placement-top.png power-stage.unrouted.kicad_pcb > /dev/null 2>&1
echo "wrote out/placement-top.png"

echo "== routing (about 2 minutes), board, design rules and copper widths"
uv run --no-project --with numpy python route.py | tail -3
"$PY" build_pcb.py 2>&1 | quiet
# fill the pours with the clearance rules loaded and save them; then check the saved copper as it is, without refilling,
# so the board that would be plotted is the board that was checked
"$CLI" pcb drc --refill-zones --save-board -o out/drc-fill.rpt power-stage.kicad_pcb 2>&1 | quiet
rm -f out/drc-fill.rpt
"$CLI" pcb drc --severity-all --schematic-parity -o out/drc.rpt power-stage.kicad_pcb 2>&1 | quiet
$PY3 drc_summary.py out/drc.rpt
"$PY" width_check.py 2>&1 | quiet | tail -1
"$CLI" pcb render --side top --width 1800 --height 1300 -o out/routed-top.png power-stage.kicad_pcb > /dev/null 2>&1
"$CLI" pcb render --side bottom --width 1800 --height 1300 -o out/routed-bottom.png power-stage.kicad_pcb > /dev/null 2>&1
echo "wrote out/routed-top.png, out/routed-bottom.png"
