# Parts selection

Proposes real parts for every role the workbench study defines, from vendor catalogues, and writes a BOM for an
engineer to approve. What it does and why: `docs/changes/2026-12-18-parts-selection.md`.

## Setup (once)

```
cd parts
uv sync
cp .env.example .env      # then fill in the Digi-Key (and optionally Mouser) keys; .env is never committed
```

## Run

1. Write the requirements from the study: in the workbench, **Next stages → Save parts requirements**, or from
   `workbench/`: `node tests/harness.js <study.json> --parts ../parts/requirements/<study>.parts.json`
2. Search and propose:

```
uv run python select_parts.py requirements/<study>.parts.json             # live (uses the cache for 24 h)
uv run python select_parts.py requirements/<study>.parts.json --offline   # cached responses only
uv run python select_parts.py requirements/<study>.parts.json --fixtures  # fictional test catalogue, no keys needed
uv run pytest                                                             # tests
```

A board's requirements file (`kind: board-parts-requirements`, e.g. `aux-flyback.parts.json`) adds what a study cannot
know: the exact value, the package the footprint accepts (chip size, SMA/SMB, TO-247, can diameter and lead spacing,
body size), a part number where only one part fits, and its own search words. Parts are ranked: meets every requirement,
then in stock for the build, then sold in small quantities (a full reel ranks last), then price.

Output in `out/`: `<study>.bom.csv` (one line per role, with an empty "Approved by" column), `<study>.selection.md`
(requirements, the rule behind each, the top candidates and why the others were rejected), `<study>.selection.json`.

| Folder | What |
|---|---|
| `partsel/units.py` | Reads values like `25mOhm @ 20A, 10V` out of catalogue text |
| `partsel/categories.py` | Per category: which catalogue parameter holds each requirement, and what to search for |
| `partsel/select.py` | Checks each part against its role, sizes parallel banks, ranks |
| `partsel/vendors/` | Digi-Key v4 and Mouser clients, LCSC placeholder, response cache, fictional fixture vendor |
| `requirements/` | Requirement files written by the workbench (whole study, by role) or by a board's `bom.py` (every part on a board, with its footprint) |
| `tests/` | Tests on the fictional catalogue (manufacturer "Fixture Semi": not real parts) |
