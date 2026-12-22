# Setting up a machine

This sets up a Mac or a Windows PC to run the whole pipeline: the workbench, magnetics, parts search, schematic, board and checks. Linux works too, with the same tools from your distribution.

If you use Claude Code, open it in the repo folder and ask it to "set up this machine following SETUP.md". It reads this file and `CLAUDE.md`. It asks before installing anything.

## 1. Install the tools

| Tool | Why | macOS (Homebrew) | Windows (winget, in PowerShell) |
|---|---|---|---|
| Git | the repo; on Windows it also gives **Git Bash**, which runs the build scripts | `xcode-select --install` | `winget install Git.Git` |
| KiCad **10** | schematic, board, `kicad-cli`, and its own Python with `pcbnew` | `brew install --cask kicad` | `winget install KiCad.KiCad` |
| uv | runs the Python tools with their packages (numpy, scipy, matplotlib, pytest) | `brew install uv` | `winget install astral-sh.uv` |
| Node.js 18+ | the workbench engine on the command line | `brew install node` | `winget install OpenJS.NodeJS.LTS` |
| Python 3.10+ | the plain scripts; optional, because uv can provide one (`uv python install 3.12`) | `brew install python@3.12` | `winget install Python.Python.3.12` |
| Docker | optional: only for the Elmer FEM cross-check in `magnetics/elmer` | Docker Desktop | Docker Desktop |
| FEMM 5 | optional: a second field solver for the coil (`magnetics/femm`) | installer from femm.info | installer from femm.info |

**Download sources.** Take every tool from the maker's own site or the package managers above:
- kicad.org
- docs.astral.sh/uv
- nodejs.org
- git-scm.com
- python.org
- docker.com
- femm.info

**KiCad must be version 10.** The board files are KiCad 10 files, and an older KiCad cannot open them.

**Where KiCad is looked for:**
- **macOS:** `/Applications/KiCad/KiCad.app`.
- **Windows:** `C:\Program Files\KiCad\10.0`.
- **Anywhere else:** set `KICAD_DIR` to the install folder. `tools/kicad-env.sh` gives examples.

**Open KiCad once after installing.** Accept its default library tables, then close it.

## 2. Get the repo

```bash
git clone https://github.com/ranmanlabs/power-electronics-pipeline.git
```

```bash
cd power-electronics-pipeline
```

**On Windows**, run every command in this guide in **Git Bash**, not in PowerShell or cmd. The build scripts are bash scripts. The repo's `.gitattributes` keeps them, and the KiCad files, with Unix line endings, so a checkout on Windows works the same way.

## 3. Check the machine

```bash
tools/check-setup.sh
```

The check:
- marks each tool `ok`, `MISSING` (with the command to install it) or `optional`;
- changes nothing;
- never prints key values.

Install whatever is missing, then run it again.

## 4. Your own parts-search keys (optional)

The live Digi-Key search needs **your own** API keys. Do not use or share anyone else's.

```bash
cp parts/.env.example parts/.env
```

Then fill in `DIGIKEY_CLIENT_ID` and `DIGIKEY_CLIENT_SECRET` from your app at https://developer.digikey.com. The file explains each setting.

`parts/.env` is git-ignored: never commit it, and never paste keys into chat, issues or pull requests. Without keys the parts tool still runs on cached results (`--offline`) or on its test catalogue (`--fixtures`).

## 5. Prove the setup

Run these from the repo root. Each line says what a good result looks like.

```bash
node workbench/tests/harness.js | tail -1
```

Should report all reference checks passing.

```bash
(cd parts && uv run pytest -q)
```

Should report all tests passed.

```bash
uv run --no-project --with pytest python -m pytest bringup/tests -q
```

Should report all tests passed.

```bash
hardware/kicad/power-stage/make.sh
```

This takes about 3 minutes and should end with `DRC: clean apart from the reviewed items above`.

```bash
git status --short
```

After the board build this should show no changes, or only renders and reports. The build is repeatable: the same inputs give the same board.

If any of these fail on a fresh checkout, the setup is the problem, not the design. Run `tools/check-setup.sh` first.

## Running the workbench in a browser

```bash
python3 -m http.server 8765 --directory workbench
```

Then open http://localhost:8765. On Windows, use `python` instead of `python3` if needed.
