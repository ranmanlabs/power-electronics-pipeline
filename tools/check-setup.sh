#!/usr/bin/env bash
# Checks that this machine has what the pipeline needs, and says what to install for anything missing.
#   tools/check-setup.sh            (from the repo root; on Windows run it in Git Bash)
# Changes nothing. Never prints key values. Exit code 1 if something required is missing.
cd "$(dirname "$0")/.."
. tools/kicad-env.sh

missing=0
ok()   { printf '  ok       %s\n' "$1"; }
bad()  { printf '  MISSING  %s\n           %s\n' "$1" "$2"; missing=1; }
opt()  { printf '  optional %s\n           %s\n' "$1" "$2"; }

case $_os in
  mac) hint_kicad="brew install --cask kicad   (or https://www.kicad.org/download/macos/)"
       hint_uv="brew install uv   (or https://docs.astral.sh/uv/getting-started/installation/)"
       hint_node="brew install node   (or https://nodejs.org)"
       hint_py="brew install python@3.12   (or let uv provide one: uv python install 3.12)" ;;
  win) hint_kicad="winget install KiCad.KiCad   (or https://www.kicad.org/download/windows/)"
       hint_uv="winget install astral-sh.uv   (or https://docs.astral.sh/uv/getting-started/installation/)"
       hint_node="winget install OpenJS.NodeJS.LTS   (or https://nodejs.org)"
       hint_py="winget install Python.Python.3.12   (or let uv provide one: uv python install 3.12)" ;;
  *)   hint_kicad="see https://www.kicad.org/download/linux/ (KiCad 10)"
       hint_uv="see https://docs.astral.sh/uv/getting-started/installation/"
       hint_node="see https://nodejs.org"
       hint_py="your distribution's python3 (3.10 or later)" ;;
esac

echo "Required"
command -v git > /dev/null 2>&1 && ok "git $(git --version | awk '{print $3}')" || bad "git" "https://git-scm.com/downloads (on Windows this also installs Git Bash)"

if command -v uv > /dev/null 2>&1; then ok "uv $(uv --version | awk '{print $2}')"; else bad "uv (runs the Python tools and their packages)" "$hint_uv"; fi

if command -v node > /dev/null 2>&1; then
  v=$(node --version); major=${v#v}; major=${major%%.*}
  [ "$major" -ge 18 ] 2>/dev/null && ok "node $v" || bad "node 18 or later (found $v)" "$hint_node"
else
  bad "node (runs the workbench engine from the command line)" "$hint_node"
fi

case "$PY3" in
  uv*) opt "no python3 on PATH: the builds will use one from uv (uv python install 3.12)" "$hint_py" ;;
  *)   ok "$($PY3 --version 2>&1) ($PY3)" ;;
esac

if [ -x "$KICAD_CLI" ] || command -v "$KICAD_CLI" > /dev/null 2>&1; then
  kv=$("$KICAD_CLI" version 2>/dev/null | tail -1)
  case "$kv" in
    10.*) ok "KiCad $kv ($KICAD_DIR)" ;;
    *)    bad "KiCad 10 (found ${kv:-an unknown version} at $KICAD_DIR)" "$hint_kicad" ;;
  esac
  if "$KICAD_PY" -c "import pcbnew" > /dev/null 2>&1; then ok "KiCad's Python with pcbnew ($KICAD_PY)"
  else bad "KiCad's Python with pcbnew (tried $KICAD_PY)" "reinstall KiCad 10 with its scripting support, or set KICAD_DIR"; fi
  [ -d "$KICAD_SYMBOLS" ] && ok "KiCad symbol libraries" || bad "KiCad symbol libraries ($KICAD_SYMBOLS)" "install KiCad's libraries with KiCad"
  [ -d "$KICAD_FOOTPRINTS" ] && ok "KiCad footprint libraries" || bad "KiCad footprint libraries ($KICAD_FOOTPRINTS)" "install KiCad's libraries with KiCad"
else
  bad "KiCad 10 (looked for $KICAD_CLI)" "$hint_kicad; installed elsewhere: set KICAD_DIR (see tools/kicad-env.sh)"
fi

echo
echo "For live parts search (parts/)"
if [ -f parts/.env ]; then
  if grep -Eq '^DIGIKEY_CLIENT_ID=.+' parts/.env && grep -Eq '^DIGIKEY_CLIENT_SECRET=.+' parts/.env; then
    ok "parts/.env has Digi-Key keys (values not shown)"
  else
    opt "parts/.env has no Digi-Key keys yet" "add your own from https://developer.digikey.com (see parts/.env.example); --offline and --fixtures work without them"
  fi
else
  opt "parts/.env not there" "cp parts/.env.example parts/.env, then add your own Digi-Key keys; never commit it"
fi

echo
echo "Optional"
command -v docker > /dev/null 2>&1 && ok "docker (Elmer FEM cross-check, magnetics/elmer)" \
  || opt "docker: only for the Elmer FEM cross-check (magnetics/elmer)" "https://docs.docker.com/get-docker/"
if command -v uv > /dev/null 2>&1 && uv run --no-project --with PyOpenMagnetics python -c "import PyOpenMagnetics" > /dev/null 2>&1; then
  ok "PyOpenMagnetics (workbench/runner/om_runner.py), through uv"
else
  opt "PyOpenMagnetics: only for workbench/runner/om_runner.py" "uv run --no-project --with PyOpenMagnetics python workbench/runner/om_runner.py ... fetches it"
fi
if [ "$_os" = win ]; then
  [ "$(git config core.autocrlf)" = "true" ] && opt "git core.autocrlf is true" ".gitattributes keeps scripts and KiCad files with LF endings anyway" || true
fi

echo
if [ $missing = 0 ]; then
  echo "Everything required is here. Next: hardware/kicad/power-stage/make.sh (about 3 minutes) should end with"
  echo "\"DRC: clean apart from the reviewed items above\"."
else
  echo "Install what is MISSING above, then run tools/check-setup.sh again."
fi
exit $missing
