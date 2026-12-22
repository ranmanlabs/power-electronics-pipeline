# The repo is ready for the team: setup on macOS and Windows, house rules for Claude Code

**Date:** 2026-12-22
**For:** everyone who will clone the repo and work in it

## What changed, in short

- **The build scripts no longer assume a Mac.** They find KiCad 10 on macOS, Windows (in Git Bash) and Linux.
- `SETUP.md` explains how to install the tools, and `tools/check-setup.sh` tells each person what is missing on their machine.
- `CLAUDE.md` gives every engineer's Claude Code the same house rules:
  - keys stay local;
  - people sign off;
  - decisions belong to their owners;
  - every change gets a change note;
  - nothing is pushed without asking.
- The power board builds from any workbench study: `STUDY=<study.json> hardware/kicad/power-stage/make.sh`.
- **A fresh clone passes everything:** the setup check, all three test suites, and both board builds. Both boards come out byte-identical to the committed ones.

## 1. What was wrong

The two boards' `make.sh` scripts, and three scripts they call, pointed straight at `/Applications/KiCad/KiCad.app`. On Windows or Linux the build stopped at the first KiCad step. The scripts also ran under `/bin/sh` and called `python3`, which a Windows PC usually does not have.

The repo also had no setup guide. An engineer's Claude Code would have started without any of the rules this project works by.

## 2. Finding KiCad (`tools/kicad-env.sh`)

Both board builds read this one file. It sets:
- `kicad-cli`;
- KiCad's own Python, the one that has `pcbnew`;
- the symbol and footprint folders;
- a Python 3.10+ for the plain scripts: `python3`, else `python`, else one from uv.

| System | KiCad looked for in |
|---|---|
| macOS | `/Applications/KiCad/KiCad.app/Contents` |
| Windows | `C:\Program Files\KiCad\10.0` |
| Linux | `/usr` (the distribution's KiCad package) |

`KICAD_DIR` overrides the folder. If KiCad is not found, the build stops with a message saying where it looked.

`place.py` on both boards now takes `--footprints <folder> --cli <kicad-cli>` instead of a macOS app path. The scripts run under bash: on Windows that means Git Bash, which comes with Git.

## 3. Line endings (`.gitattributes`)

On Windows, git can convert files to CRLF line endings on checkout. That breaks the bash scripts, and it would make a rebuilt board look changed. Scripts, KiCad files and the other text files are now kept with LF endings on every system.

The CSV outputs are left exactly as written. Python writes them with CRLF on every system.

## 4. Setup check (`tools/check-setup.sh`)

For each tool, the check shows `ok`, `MISSING` (with the install command for that system: Homebrew on macOS, winget on Windows) or `optional`. It covers:
- **Required:** git, uv, Node 18+, Python 3.10+, KiCad 10 and its Python with `pcbnew`, and KiCad's libraries.
- **For the live parts search:** whether `parts/.env` has Digi-Key keys. It never shows their values.
- **Optional:** Docker, for the Elmer cross-check, and PyOpenMagnetics.

It changes nothing on the machine.

## 5. House rules (`CLAUDE.md`)

Claude Code reads this file in every session started in the repo. It covers:
- **The rules:**
  - secrets;
  - human sign-off, with the "Approved by" table left for people;
  - the named owners of open decisions (Aman, Vaidahi);
  - mains safety;
  - change notes;
  - no push without being asked;
  - official install sources only;
  - honest reporting of failed checks.
- The flow from study to bring-up, and the checks to run after a change.
- **What workbench changes do and do not do.** For an existing product the analysis, schematic, rules and checks follow the new values. The board layouts are tuned by hand, so big changes need layout work. A new product means new board folders, with Claude Code assisting the engineer.
- **Team practice.** A branch per change. Generated board files do not merge, so one owner per board at a time.

## 6. How it was tested

**On this Mac**, both boards were rebuilt with the new KiCad lookup. The board and schematic files came out byte-identical to the committed ones.

**In a fresh clone of the repo** in another folder:
- `tools/check-setup.sh` reported everything required present, and `parts/.env` as optional, since a clone has no keys.
- The workbench harness passed all 27 of 27 reference checks.
- The parts tests passed (28) and the bring-up tests passed (13).
- Both `make.sh` builds ended "DRC: clean apart from the reviewed items above". Their boards and schematics were identical to the commit, and only dates changed in the reports and PDFs.
- `STUDY=` worked with a path given from the repo root and with an absolute path.

**Not tested: Windows and Linux.** There was no Windows or Linux machine to run on. The first engineer on Windows should run `tools/check-setup.sh` and `hardware/kicad/power-stage/make.sh`, and report anything that fails. The places most likely to need a fix are:
- KiCad's install folder, if not `C:\Program Files\KiCad\10.0`;
- KiCad's bundled `python.exe` and `pcbnew`;
- Git Bash passing Windows paths to KiCad.

## Still open

1. **Share the repo.** Create a private repository on the team's git host and add the engineers. Then push this repo there; the push is done only on request.
2. **Each engineer gets their own Digi-Key API keys** for the live parts search.
3. **First Windows run:** see section 6.
