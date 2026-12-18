"""Footprints for this board's in-house magnetics, into power-stage.pretty. Plain text, no KiCad needed: python3 gen_fp.py

All three are PLACEHOLDERS sized for the likely core, flat on the board, until the cores are chosen (the PFC inductors to
the OpenMagnetics design, the chokes once the EMI model covers common mode). Each is a circle for the wound toroid with its
leads in plated holes under the winding's edge; the courtyard is the winding's outline plus 0.5 mm.
  L_Toroid_Flat_D47mm_P25mm         PFC inductor L10/L11 (518 µH, 10 A peak): about a 47 mm powder toroid wound, 2 leads 25 mm apart
  L_Toroid_Flat_D40mm_P20mm         differential-mode choke L1/L2 (140 µH, 15 A): about a 40 mm powder toroid wound
  L_CommonMode_Toroid_Flat_D40mm    common-mode choke L3: two windings, pins 1-2 (line) and 3-4 (neutral), 10 mm between them
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIB = HERE / "power-stage.pretty"


def footprint(name, descr, dia, pads, hole, pad):
    r = dia / 2
    out = [f'(footprint "{name}"', '\t(version 20241229)', '\t(generator "power_stage_gen_fp")', '\t(generator_version "10.0")', '\t(layer "F.Cu")',
           f'\t(descr "{descr}")', '\t(tags "toroid inductor in-house placeholder")',
           f'\t(property "Reference" "REF**" (at 0 {-r - 1.5:.2f} 0) (layer "F.SilkS") (effects (font (size 1.5 1.5) (thickness 0.2))))',
           f'\t(property "Value" "{name}" (at 0 {r + 1.5:.2f} 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))',
           '\t(attr through_hole)']
    for layer, rr, w in (("F.Fab", r, 0.1), ("F.SilkS", r + 0.12, 0.12), ("F.CrtYd", r + 0.5, 0.05)):
        out.append(f'\t(fp_circle (center 0 0) (end {rr:.2f} 0) (stroke (width {w}) (type solid)) (fill no) (layer "{layer}"))')
    for num, x, y in pads:
        shape = "rect" if num == "1" else "circle"
        out.append(f'\t(pad "{num}" thru_hole {shape} (at {x:g} {y:g}) (size {pad:g} {pad:g}) (drill {hole:g}) (layers "*.Cu" "*.Mask") (remove_unused_layers no))')
    out.append(")")
    (LIB / f"{name}.kicad_mod").write_text("\n".join(out) + "\n")


def main():
    LIB.mkdir(exist_ok=True)
    footprint("L_Toroid_Flat_D47mm_P25mm", "PFC inductor, in-house toroid about 47 mm wound, flat; leads 25 mm apart for wire up to 1.8 mm. Placeholder until the core is chosen",
              47.0, [("1", -12.5, 0), ("2", 12.5, 0)], 2.2, 4.0)
    footprint("L_Toroid_Flat_D40mm_P20mm", "Differential-mode choke, in-house toroid about 40 mm wound, flat; leads 20 mm apart. Placeholder until the core is chosen",
              40.0, [("1", -10.0, 0), ("2", 10.0, 0)], 2.2, 4.0)
    footprint("L_CommonMode_Toroid_Flat_D40mm", "Common-mode choke, in-house toroid about 40 mm wound, flat; windings 1-2 and 3-4, 10 mm apart. Not sized yet",
              40.0, [("1", -10.0, -5.0), ("2", 10.0, -5.0), ("3", -10.0, 5.0), ("4", 10.0, 5.0)], 2.2, 4.0)
    print(f"wrote 3 footprints to {LIB.name}")


if __name__ == "__main__":
    main()
