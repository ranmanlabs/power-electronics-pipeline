# Parts selection from the workbench study, 18 December 2026

**For:** Aman, Vaidahi, Sharat, and whoever approves the BOM
**Applies to:** the 2 kW induction heater. The other applications get requirement files once their stages are modelled to the same depth.

## Summary

The workbench now writes a **parts requirements file**: one line per part in the design, giving what each part must withstand, the figure behind every limit and the rule applied. A new tool in `parts/` reads that file, searches vendor catalogues, checks every candidate against every limit, and writes:
- a proposed BOM;
- a report showing why each part was chosen and why the others were rejected.

Nothing is chosen silently. Every proposed part still needs an engineer to check its datasheet and sign it off.

**Status:** the selection logic works and is tested, but only on a fictional test catalogue. It has not searched a real catalogue yet, because that needs Digi-Key API keys (see "What we need from you").

---

## 1. Parts requirements (workbench)

On **Next stages → Parts requirements for component selection**, the workbench shows a table of every part and its limits. **Save parts requirements** writes it as a file. For the induction heater there are 22 roles:

| Stage | Parts |
|---|---|
| EMI filter | fuse, varistor, X2 and Y capacitors, differential-mode choke, inrush thermistor, bypass relay, discharge resistors; common-mode choke listed as **not sized yet** |
| PFC | GaN or SiC fast-leg switches (4), line-frequency switches (2), bulk capacitor bank; boost inductors made in-house |
| Inverter | switches (2), resonant capacitor bank, film DC-link capacitor, isolated gate driver; work coil made in-house |
| Auxiliary supply | flyback switch, output rectifier, output capacitor; transformer made in-house |

Each limit records the rule behind it, so it can be checked and overridden. The rules:

| Part type | Rule |
|---|---|
| Semiconductors, voltage | rating ≥ peak applied ÷ stage derating (80%) |
| Semiconductors, current | 25 °C rating ≥ 2 × RMS and ≥ peak ÷ 0.8 (datasheet 25 °C figures are optimistic) |
| Electrolytics | rating ≥ 1.1 × peak bus (80% derating is not available in 450 V parts) |
| Film capacitors | DC rating ≥ peak ÷ 0.8 |
| X2/Y capacitors | rated for the highest mains RMS voltage |
| Fuse | current ≥ input RMS ÷ 0.75; voltage ≥ highest mains |
| Resistors | power ≥ 2 × dissipation; voltage ≥ peak ÷ 0.8 |

Some limits tie parts back to the model:
- The **inverter switches** must have an on-resistance no higher than the value the loss figure assumes. Otherwise the efficiency the workbench reports is not achievable with that part.
- The **resonant capacitor** bank must land within ±3% of the design value and have a tolerance of ±5% or better. Vessel detection relies on that tolerance (see the coil field-model note).
- The **PFC fast leg** must be GaN or SiC. In continuous-conduction totem-pole operation, a silicon MOSFET's body diode is hard-switched.
- The **PFC line-frequency switches** may lose at most 0.25% of output power in conduction. That works out to an on-resistance of 20 mΩ or less at 25 °C.

Some quantities the workbench does not model yet. Those requirements were added here, each with its rule stated:
- **Film DC-link capacitor:** its value keeps the switching ripple under 5% of the bus voltage, and its current is the AC part of the switch current (about 13 A rms). That current needs a film capacitor at the bridge; the electrolytics cannot carry it.
- **Bulk capacitors:** their ripple current is the 100 Hz component only.
- **Gate driver:** its transient immunity is twice the switching edge.

---

## 2. Selection (`parts/`)

For each role the tool:
1. **Searches** with several narrow keyword searches, because vendors rank results by relevance and one broad search misses parts.
2. **Reads** each limit from the part's catalogue parameters. A value the catalogue does not list makes the part **unverified**, never "meets".
3. **Sizes parallel banks** (bulk, resonant and DC-link capacitors). The count is chosen so that the total capacitance and the total ripple current are both met, and, for the resonant capacitor, so the total stays inside its window.
4. **Rejects** parts that are obsolete or not recommended for new designs.
5. **Ranks** parts in this order:
   - parts that meet every limit;
   - then those with enough stock for the build;
   - then by cost per board at the build quantity (5 boards by default; use `--boards` to change it).
6. **Cross-checks** the chosen part's stock and price at Mouser by part number, if a Mouser key is set.

**Vendors:**
- **Digi-Key** finds the candidates, because its catalogue lists the parameters we check.
- **Mouser** is the second source: its search returns too few parameters to find candidates.
- **LCSC** is first in the workbench's stated preference, but it has no open search API. It is a placeholder until we have access.

**Outputs** in `parts/out/`:
- `<study>.bom.csv`: one line per role, with a status of "proposed, meets" or "proposed, unverified", a "to check on datasheet" list, and an empty **Approved by** column;
- `<study>.selection.md`: the requirements, the rules, the top five candidates per role and the reason each loser lost;
- `<study>.selection.json`.

Vendor responses are cached for 24 hours in `parts/cache/` (not committed), so re-runs do not use up the daily API quota.

### How it was tested

The tests run on a fictional catalogue (manufacturer "Fixture Semi", part numbers starting with FX-) shaped like Digi-Key's responses. They check:
- reading values such as `25mOhm @ 20A, 10V` and `±5%`;
- a 650 V switch with too high an on-resistance is rejected;
- a part whose on-resistance is not listed is marked unverified;
- an obsolete part is rejected, and a part short of stock is ranked down;
- silicon MOSFETs are refused for the PFC fast leg;
- the resonant bank: 2 × 0.22 µF (0.44 µF) is accepted, while 3 × 0.15 µF and 1 × 0.47 µF fall outside ±3%; wrong voltage, tolerance and dielectric are each rejected;
- a 250 V fuse is refused on a 277 V input;
- price breaks are applied correctly;
- an end-to-end run writes the BOM.

21 tests, all passing.

**Not yet tested:** a live Digi-Key search. The client follows Digi-Key's v4 documentation and reads its fields defensively: a renamed field shows up as "unverified", not as a wrong pass. The first live run must be checked by hand against a few product pages.

---

## Limits

- **Electrical limits only.** Thermal design (heatsink, junction temperature), package and footprint choice, creepage, and safety approvals (X/Y class is checked; agency marks are not) remain engineering checks.
- **Some datasheet values are not in catalogues**, so they are listed under "to check" instead: MOSFET output charge (the zero-voltage switching check assumes it), film capacitor AC rating against frequency, the varistor clamping voltage at our surge current, fuse I²t against the inrush pulse.
- **The requirements change with the study.** Parts proposed while checks are still open (seven in the saved study) may have to change.
- **Not modelled yet:** the common-mode choke, the controller, sensing and the gate-drive supply. They will come with the schematic (step 4).

## What we need from you

1. **Digi-Key API access** (free): someone in the company registers an organisation and a production app at developer.digikey.com with "Product Information V4", then puts the client ID and secret in `parts/.env`. That file is git-ignored, so the keys never go into the repository. Set `DIGIKEY_SITE=IN` and `DIGIKEY_CURRENCY=INR` for Indian pricing.
2. **Mouser API key** (optional, free): mouser.com/api-hub.
3. **LCSC:** if LCSC is to stay first preference, ask LCSC about API access.
4. **Build quantity:** default 5 boards; confirm.
