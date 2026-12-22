# Power electronics design pipeline: notes for Claude Code

Engineers enter values in the workbench. The pipeline turns them into:
- analysis, including FEM of the magnetics;
- a KiCad schematic and board;
- parts from vendor catalogues;
- checks, a BOM, fabrication outputs and a bring-up plan.

Everything it produces is a **draft for engineers to review**. The pipeline proposes; named people sign off. See `README.md` for the stages and `SETUP.md` for installing the tools.

## Golden rules for design values

Every design value needs an argument: at least two independent kinds of evidence that agree (norms, reference designs, standards, our calculations, FEM or OpenMagnetics), kept in `evidence/<study>.json`. **Use the `golden-rules` skill** (`.claude/skills/golden-rules/SKILL.md`) whenever a value is chosen, changed or reviewed, and to walk an engineer through a design.

## Rules that always apply

- **Secrets stay local.** Vendor API keys live in `parts/.env`, which is git-ignored, and each engineer has their own.
  - Never commit that file, print a key, or paste one into chat, an issue, a pull request or a commit.
  - Never use or ask for someone else's keys.
  - The `.gitignore` also covers `*.key` and `secrets/`.
- **Sign-off is human.** A named engineer signs off:
  - the schematic;
  - every power-stage layout;
  - mains bring-up.

  The "Approved by" table in a change note stays empty until that person fills it in. Never fill it, and never describe a board as ready to order, fabricate or power up.
- **Decisions belong to their owners.** Some decisions belong to named engineers. Mark these **provisional** or **OPEN** with the owner's name; do not settle them.
  - **Aman (system):** the mains range and efficiency target, clearance and creepage figures, and the earth-continuity current.
  - **Vaidahi (induction heater):** the coil, the inverter switch and resonant capacitor, and the control-board rail currents.

  The workbench's run sheet lists who enters what.
- **Mains safety.** Anything powered from the mains is handled by a named engineer, on an isolation transformer, with current-limited start-up. Bring-up documents keep these steps.
- **Every change gets a change note** in `docs/changes/YYYY-MM-DD-<topic>.md`, written for the engineers:
  - what changed and why;
  - what was wrong before, with numbers;
  - what is still open, and how to check it.

  Follow the existing notes for shape: a short summary first, plain sentences, and tables for figures. When a later change makes an older note wrong, correct the older note and say so in it.
- **Commit often, with clear messages.** Never push, force-push, rewrite shared history or merge into `main` unless the engineer asks you to.
- **Install only from official sources:**
  - the makers' own sites;
  - Homebrew, winget, or the distribution's package manager;
  - PyPI, through uv.

  Ask before installing anything. Do not change the engineer's global KiCad settings or library tables.
- **Don't guess at results.** If a check fails, say so and show the output. If a step was skipped or could not be checked, say which one.

## How the work flows

1. **Study (workbench).** The engineer changes values in the workbench, which runs in a browser; `SETUP.md` shows how to start it. They export the study from the Study tab and save it under `workbench/tests/studies/<name>-<date>.json`. `node workbench/tests/harness.js <study.json>` runs the same engine and checks from the command line.
2. **Magnetics:**
   - `magnetics/` holds the coil FEM and the flyback transformer;
   - OpenMagnetics runs through `workbench/runner/om_runner.py`;
   - the Elmer cross-check needs Docker.
3. **Parts:** `parts/select_parts.py` searches Digi-Key against the requirements a board writes. It runs live with keys, `--offline` on the cache, or `--fixtures` with no keys.
4. **Boards:** one folder per board in `hardware/kicad/`. `make.sh` rebuilds a board from its inputs and stops at the first failed check.
   - `hardware/kicad/power-stage/make.sh` takes another study with `STUDY=<study.json>`.
   - `tools/kicad-env.sh` finds KiCad on macOS, Windows (Git Bash) and Linux. Set `KICAD_DIR` if it is somewhere else.
5. **Bring-up:** `bringup/<board>/plan.py doc` writes the bring-up document. `plan.py check` compares measured results with the models.

## Checks to run after a change

- Workbench: `node workbench/tests/harness.js | tail -1`. All reference checks should pass.
- Parts: `cd parts && uv run pytest -q`.
- Evidence: `python3 evidence/evidence.py check evidence/<study>.json`, which lists what is open or in conflict; and `uv run --no-project --with pytest python -m pytest evidence/tests -q`.
- FEMM job: `cd magnetics && uv run --with pytest python -m pytest femm -q`.
- Bring-up: `uv run --no-project --with pytest python -m pytest bringup/tests -q`.
- A board: its `make.sh`. Each board's README says what a clean run ends with.
  - DRC runs on the **saved** copper, never on a refill.
  - The routes are repeatable: `PYTHONHASHSEED=0`, which `kicad-env.sh` sets.
  - Changing the shared aux router (`hardware/kicad/aux-flyback/route.py`) must leave the aux board's routes unchanged unless that is the point of the change.

## What changing the workbench values does, and does not, do

**For an existing product**, the analysis, magnetics, parts requirements, generated schematic, design rules and checks all follow the new values.

**The board layouts do not.** Part positions, keep-outs, routing order and lanes are tuned by hand in each board's `place.py` and `route.py`. Large changes need layout work:
- new parts;
- a new outline;
- very different currents or voltages.

If a rebuild fails or the width check comes out short, report it plainly. Propose the layout change; don't loosen a rule to make a check pass.

**A new product** means a new study and new board folders: copy the closest existing board as a starting point. It is engineering work with Claude Code assisting, and it ends in drafts for sign-off.

## Working as a team

- Work on a branch per change and open a pull request. Generated board files (`*.kicad_pcb`, `*.kicad_sch`) do not merge, so **one person owns a board at a time**. If two people need the same board, agree on the owner first.
- `.gitattributes` keeps scripts and KiCad files with Unix line endings on every system. Do not convert them.
- `routes.json`, `geometry.json` and fabrication outputs are rebuilt by `make.sh` and are not committed.
