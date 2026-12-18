"""Footprint for T1 on TDK coil former B66206B1110T001 (E 20/10/6, horizontal, 10 pins), into aux-flyback.pretty.
Run with KiCad's Python:  <KiCad.app>/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 gen_fp.py

From TDK's E 20/10/6 datasheet (10/22), coil former drawing FEK0105-U-E, hole arrangement viewed in mounting direction:
two rows 15.24 mm apart, five pins per row at 3.81 mm, pins 0.45 mm square, holes 1.0 +0.1 mm; former body
22 × 21.2 mm, 16.8 mm high. Former pins 1-5 form one row and 10-6 the other, 10 opposite 1 (the datasheet's
first-angle projection: the view under the front view is from above).

Pads are numbered by the schematic symbol (Device:Transformer_SP_1S): 1 PR1, 2 PM (tap), 3 PR2, 4 S1, 5 S2.
Former pin -> pad: 1 -> 1, 3 -> 2, 5 -> 3, 6 -> 4, 10 -> 5. Former pins 2, 4, 7, 8, 9 are not used: plain holes,
no copper, so nothing sits between the high-voltage pads. The winding sheet (magnetics/flyback/T1-winding-spec.md)
uses the same numbers.
"""
from pathlib import Path

import pcbnew

HERE = Path(__file__).resolve().parent
LIB = HERE / "aux-flyback.pretty"
NAME = "TDK_B66206B1110T001_EF20_Horizontal_10pin"
ROW, PITCH, HOLE, PAD = 15.24, 3.81, 1.1, 2.0  # hole: 1.0 +0.1 mm from TDK, at the top of its tolerance
BODY = (22.0, 21.2)
PAD_OF_PIN = {1: "1", 3: "2", 5: "3", 6: "4", 10: "5"}


def pin_xy(pin):
    """Former pin position, component side view: pins 1..5 left to right on the lower row, 10..6 on the upper."""
    if pin <= 5:
        return -2 * PITCH + (pin - 1) * PITCH, ROW / 2
    return -2 * PITCH + (10 - pin) * PITCH, -ROW / 2


def rect(fp, layer, a, b, w):
    s = pcbnew.PCB_SHAPE(fp)
    s.SetShape(pcbnew.SHAPE_T_RECT)
    s.SetStart(pcbnew.VECTOR2I_MM(-a, -b))
    s.SetEnd(pcbnew.VECTOR2I_MM(a, b))
    s.SetLayer(layer)
    s.SetWidth(pcbnew.FromMM(w))
    fp.Add(s)


def main():
    pcbnew.KIID.SeedGenerator(1)  # fixed IDs: a rebuild of the same design writes the same file
    fp = pcbnew.FOOTPRINT(None)
    fp.SetFPID(pcbnew.LIB_ID("aux-flyback", NAME))
    fp.SetLibDescription("TDK coil former B66206B1110T001 for E 20/10/6 (EF 20), horizontal, 10 pins (2 × 5, 3.81 mm, rows 15.24 mm); "
                         "pads numbered for Device:Transformer_SP_1S; unused former pins as plain holes")
    fp.SetKeywords("transformer EF20 E20/10/6 TDK B66206 flyback")
    fp.SetAttributes(pcbnew.FP_THROUGH_HOLE)
    for pin in range(1, 11):
        x, y = pin_xy(pin)
        pad = pcbnew.PAD(fp)
        num = PAD_OF_PIN.get(pin)
        if num:
            pad.SetNumber(num)
            pad.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
            pad.SetShape(pcbnew.PADSTACK.ALL_LAYERS, pcbnew.PAD_SHAPE_RECT if num == "1" else pcbnew.PAD_SHAPE_CIRCLE)
            pad.SetSize(pcbnew.PADSTACK.ALL_LAYERS, pcbnew.VECTOR2I_MM(PAD, PAD))
            pad.SetLayerSet(pad.PTHMask())
        else:
            pad.SetNumber("")
            pad.SetAttribute(pcbnew.PAD_ATTRIB_NPTH)
            pad.SetShape(pcbnew.PADSTACK.ALL_LAYERS, pcbnew.PAD_SHAPE_CIRCLE)
            pad.SetSize(pcbnew.PADSTACK.ALL_LAYERS, pcbnew.VECTOR2I_MM(HOLE, HOLE))
            pad.SetLayerSet(pad.UnplatedHoleMask())
        pad.SetDrillSize(pcbnew.VECTOR2I_MM(HOLE, HOLE))
        pad.SetFPRelativePosition(pcbnew.VECTOR2I(round(x * 1e6), round(y * 1e6)))  # whole nanometres: no 3.809999
        fp.Add(pad)
    # keep-out under the core: MnZn ferrite is treated as a conductor and sits about 2 mm above the board, so no
    # tracks, vias or pour between the two pin rows; tracks leave the pads outwards
    KX, KY = BODY[0] / 2, ROW / 2 - PAD / 2 - 0.9
    ko = pcbnew.ZONE(fp)
    ko.SetIsRuleArea(True)
    ko.SetDoNotAllowTracks(True)
    ko.SetDoNotAllowVias(True)
    ko.SetDoNotAllowZoneFills(True)
    ko.SetDoNotAllowPads(False)
    ko.SetDoNotAllowFootprints(False)
    ls = pcbnew.LSET()
    ls.AddLayer(pcbnew.F_Cu)
    ls.AddLayer(pcbnew.B_Cu)
    ko.SetLayerSet(ls)
    ko.SetZoneName("under core")
    o = ko.Outline()
    o.NewOutline()
    for x, y in ((-KX, -KY), (KX, -KY), (KX, KY), (-KX, KY)):
        o.Append(round(x * 1e6), round(y * 1e6))
    fp.Add(ko)
    a, b = BODY[0] / 2, BODY[1] / 2
    rect(fp, pcbnew.F_Fab, a, b, 0.1)
    rect(fp, pcbnew.F_SilkS, a + 0.12, b + 0.12, 0.12)
    rect(fp, pcbnew.F_CrtYd, a + 0.5, b + 0.5, 0.05)
    # pin 1 mark outside the body, next to former pin 1 (pad 1)
    x1, y1 = pin_xy(1)
    m = pcbnew.PCB_SHAPE(fp)
    m.SetShape(pcbnew.SHAPE_T_CIRCLE)
    m.SetCenter(pcbnew.VECTOR2I_MM(x1 - 1.6, b + 0.9))
    m.SetEnd(pcbnew.VECTOR2I_MM(x1 - 1.6 + 0.3, b + 0.9))
    m.SetFilled(True)
    m.SetLayer(pcbnew.F_SilkS)
    m.SetWidth(pcbnew.FromMM(0.12))
    fp.Add(m)
    fp.Reference().SetPosition(pcbnew.VECTOR2I_MM(0, -b - 1.5))
    fp.Reference().SetLayer(pcbnew.F_SilkS)
    fp.Value().SetPosition(pcbnew.VECTOR2I_MM(0, 0))
    fp.Value().SetLayer(pcbnew.F_Fab)
    fp.SetReference("T**")
    fp.SetValue(NAME)
    LIB.mkdir(exist_ok=True)
    io = pcbnew.PCB_IO_MGR.FindPlugin(pcbnew.PCB_IO_MGR.KICAD_SEXP)
    io.FootprintSave(str(LIB), fp)
    print(f"wrote {LIB.name}/{NAME}.kicad_mod")


if __name__ == "__main__":
    main()
