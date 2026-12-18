# Enclosure and heatsink: new inputs and checks in the workbench

Date: 2026-12-18. Added before starting the power-stage board, so the board outline, heatsink and fan follow from values the engineers enter instead of from fixed numbers in a layout script.

## Why

The power board's outline, where the coil and mains connect, and how big the heatsink can be all depend on the enclosure. That was not an input anywhere. Without it, the layout would have to start from a guessed outline, and nothing would check whether the heatsink, the fan or the tallest capacitor fit.

The enclosure is not decided yet, so it is an input with provisional defaults. It is not a blocker. While it is unconfirmed, the checks run on the defaults and say so. Nothing else in the study depends on these values.

## What was added

A new tab, **Enclosure and heatsink**, between the power blocks and Calculations. Its inputs are stored in the study under `mech`:

| Input | Default | Used for |
|---|---|---|
| Enclosure confirmed | no | Marks every result on the tab provisional until the drawing is agreed |
| Space for the power board: length (along the airflow), width, height | 200 x 150 x 60 mm | Board outline (less a 5 mm margin to the walls), height above the board |
| Board standoff, tallest part above the board | 6 mm, 45 mm (a 35 x 45 mm 450 V snap-in capacitor) | Height check |
| Mains inlet, coil terminals, heatsink: which board edge; coil position along its edge | left, right (centre), top | Placement zones for the layout; warnings when two share an edge |
| Heatsink length, depth into the board, fin height | 150 x 40 x 45 mm | Fit and thermal resistance |
| Fan free-air flow (0 = not chosen), size, flow at the operating point, ducted or not | 0, 80 mm, 50 %, ducted | Air speed at the heatsink, air temperature rise |
| Allowed air rise | 15 K | Fan needed |
| Junction target, junction-case, case-heatsink | 110 °C, 0.5 K/W, 0.6 K/W | Heatsink resistance needed |
| Share of the PFC loss in its switches | 50 % | Until the PFC loss model is split per device |

## The checks (`workbench/engine/mech.js`)

- **mech.prov.** Shows a "check" while the enclosure is not confirmed.
- **mech.height.** The tallest part must fit under the lid: enclosure height less the standoff and the board, with 3 mm to spare.
- **mech.hsfit.** The heatsink must fit its edge and the height.
- **mech.hs.** Heatsink thermal resistance.
  - Every power device sits on one heatsink. Losses per device come from the models:
    - half-bridge switches: conduction plus turn-off at the worst operating point;
    - PFC switches: their share of the PFC loss, 80 % in the fast legs and 20 % in the line-rectifying leg;
    - SRM: the phase-leg loss per device.
  - The hottest device sets the heatsink temperature: Ths = Tj − P × (Rjc + Rcs). The heatsink needed is then Rsa ≤ (Ths − Tamb) / P total.
  - The heatsink offered is estimated by the volumetric method for extruded heatsinks: Rsa ≈ Rv / volume. Rv is taken at the upper (cautious) end of the usual design-guide ranges: 800 cm³·K/W in still air, 250 at 1 m/s, 150 at 2.5 m/s, 80 at 5 m/s.
  - The estimate is good to about ±30 %. It tells you whether a heatsink of this size can work, not which profile to buy. Confirm with the chosen profile's datasheet curve.
  - Until a fan is chosen, the heatsink is judged at the airflow of the fan the enclosure needs.
- **mech.fan / mech.air.** All losses inside the enclosure (every block's loss plus the aux loads) must leave with at most the allowed air rise: Q = P / (ρ·cp·ΔT). Without a fan, the check says how many cfm are needed. With one, it checks the air rise at the operating-point flow.
- **mech.edges, mech.hsedge.** Warnings when the coil terminals share an edge with the mains inlet (coil leads beside unfiltered mains wiring), or when the heatsink shares an edge with either.
- **mech.hole.** Optional mounting holes must lie on the board.

Two new reference checks, both worked by hand, guard the formulas:
- `mech.air`: 100 W at a 10 K rise needs 17.57 cfm.
- `mech.rsa`: two 10 W devices give 2.95 K/W.

The workbench now has 27 reference checks, all passing.

## Output for the layout

The following command writes the board outline, the edge assignments, the heatsink keep-out with its required Rsa, the fan and the mounting holes:

```bash
node workbench/tests/harness.js <study>.json --mech outline.json
```

The power board's layout script will read this file, as the aux board reads `study-aux.json`.

## Results for the 2 kW study (provisional defaults)

- **Heatsink:** 32.5 W from 8 devices. The hottest is a half-bridge switch at 8.2 W. That needs at most 1.88 K/W; the default 150 x 40 x 45 mm heatsink, with the fan that's needed, gives about 0.88 K/W. Pass.
- **Fan:** 143 W is lost inside the enclosure. Holding the air rise to 15 K needs about 34 cfm free-air; an 80 mm fan of that size is ordinary. Shows "check" until a fan is entered.
- **Height:** the 45 mm capacitor fits under 52.4 mm. Pass.
- **System section:** now shows "check" instead of "pass", because the enclosure is unconfirmed and no fan is chosen. That is the intended signal; nothing is held back by it.

## Limits

- One heatsink for all devices. A split heatsink (PFC and inverter separate) is not modelled yet.
- The PFC switch losses are a share of the PFC estimate, not a per-device loss model.
- The volumetric estimate and the lumped air rise don't replace a thermal test. Plan a thermocouple run on the heatsink and the hottest device on the first prototype.
