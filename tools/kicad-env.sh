# Finds KiCad 10 and a Python 3 on macOS, Windows (Git Bash) and Linux, for the boards' make.sh scripts. Source it:
#   . "$ROOT/tools/kicad-env.sh"
# Sets: KICAD_CLI (kicad-cli), KICAD_PY (KiCad's own Python, which has pcbnew), KICAD_SYMBOLS, KICAD_FOOTPRINTS,
#       PY3 (a Python 3.10 or later for the plain scripts).
# KiCad installed somewhere else: set KICAD_DIR to its install folder first, for example
#   macOS    KICAD_DIR=/Applications/KiCad/KiCad.app/Contents
#   Windows  KICAD_DIR="/c/Program Files/KiCad/10.0"
#   Linux    KICAD_DIR=/usr

case "$(uname -s)" in
  Darwin) _os=mac ;;
  MINGW*|MSYS*|CYGWIN*) _os=win ;;
  *) _os=linux ;;
esac

if [ -z "$KICAD_DIR" ]; then
  case $_os in
    mac) KICAD_DIR=/Applications/KiCad/KiCad.app/Contents ;;
    win) for d in "/c/Program Files/KiCad/10.0" "/c/Program Files/KiCad/10" "$LOCALAPPDATA/Programs/KiCad/10.0"; do
           [ -d "$d" ] && KICAD_DIR="$d" && break
         done ;;
    linux) KICAD_DIR=/usr ;;
  esac
fi

case $_os in
  mac)
    KICAD_CLI="$KICAD_DIR/MacOS/kicad-cli"
    KICAD_PY="$KICAD_DIR/Frameworks/Python.framework/Versions/Current/bin/python3"
    [ -x "$KICAD_PY" ] || KICAD_PY="$KICAD_DIR/Frameworks/Python.framework/Versions/3.9/bin/python3"
    KICAD_SYMBOLS="$KICAD_DIR/SharedSupport/symbols"
    KICAD_FOOTPRINTS="$KICAD_DIR/SharedSupport/footprints" ;;
  win)
    KICAD_CLI="$KICAD_DIR/bin/kicad-cli.exe"
    KICAD_PY="$KICAD_DIR/bin/python.exe"
    KICAD_SYMBOLS="$KICAD_DIR/share/kicad/symbols"
    KICAD_FOOTPRINTS="$KICAD_DIR/share/kicad/footprints" ;;
  linux)
    KICAD_CLI="$KICAD_DIR/bin/kicad-cli"
    KICAD_PY=python3  # the distribution's KiCad package installs pcbnew for the system Python
    KICAD_SYMBOLS="$KICAD_DIR/share/kicad/symbols"
    KICAD_FOOTPRINTS="$KICAD_DIR/share/kicad/footprints" ;;
esac

# a Python 3.10+ for the plain scripts: python3, else python (Windows), else one that uv provides
PY3=
for _p in python3 python; do
  if command -v "$_p" > /dev/null 2>&1 && "$_p" -c "import sys; sys.exit(sys.version_info < (3, 10))" > /dev/null 2>&1; then
    PY3=$_p
    break
  fi
done
[ -n "$PY3" ] || PY3="uv run --no-project --python 3.12 python"

kicad_env_check() {
  # stops the build with a plain message if KiCad is not where we looked
  if [ ! -x "$KICAD_CLI" ] && ! command -v "$KICAD_CLI" > /dev/null 2>&1; then
    echo "KiCad 10 not found (looked for $KICAD_CLI). Install it from https://www.kicad.org/download/ or set KICAD_DIR." >&2
    echo "Run tools/check-setup.sh for the full list." >&2
    exit 1
  fi
}
export PYTHONHASHSEED=0  # same iteration order every run, so the seeded IDs land on the same items
