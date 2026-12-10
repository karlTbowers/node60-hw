#!/usr/bin/env python3
"""void_choke.py BOARD [OUT] -- no copper fill on any layer under the common-mode choke FL501 (Microchip
AN1718 section 2.0 item 6). Draws one rule area T1S_VOID_FL501 on all six copper layers that keeps zone fill
out (tracks and vias are not forbidden by it), the choke's body plus MARGIN, and deletes the GND vias that
stand inside it, since they would join nothing there. A second run replaces the area. KiCad's Python."""
import sys, pcbnew
mm, MM = pcbnew.ToMM, pcbnew.FromMM
MARGIN = 0.2
b = pcbnew.LoadBoard(sys.argv[1]); out = sys.argv[2] if len(sys.argv) > 2 else sys.argv[1]
for z in [z for z in b.Zones() if z.GetIsRuleArea() and z.GetZoneName() == "T1S_VOID_FL501"]: b.Remove(z)
f = b.FindFootprintByReference("FL501")
# body from the fabrication layer's outline (the courtyard is wider)
xs, ys = [], []
for g in f.GraphicalItems():
    if g.GetLayer() in (pcbnew.F_Fab, pcbnew.B_Fab) and g.GetClass() == "PCB_SHAPE":
        bb = g.GetBoundingBox(); xs += [mm(bb.GetLeft()), mm(bb.GetRight())]; ys += [mm(bb.GetTop()), mm(bb.GetBottom())]
x0, x1, y0, y1 = min(xs) - MARGIN, max(xs) + MARGIN, min(ys) - MARGIN, max(ys) + MARGIN
z = pcbnew.ZONE(b); z.SetZoneName("T1S_VOID_FL501"); z.SetIsRuleArea(True)
ls = pcbnew.LSET()
for l in ("F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "B.Cu"): ls.AddLayer(b.GetLayerID(l))
z.SetLayerSet(ls)
z.SetDoNotAllowTracks(False); z.SetDoNotAllowVias(False); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
z.SetDoNotAllowZoneFills(True)
o = z.Outline(); o.RemoveAllContours(); o.NewOutline()
for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)): o.Append(MM(x), MM(y))
b.Add(z)
print(f"T1S_VOID_FL501: all six layers, box ({x0:.3f}, {y0:.3f}, {x1:.3f}, {y1:.3f})")
for t in list(b.GetTracks()):
    if t.GetClass() == "PCB_VIA" and t.GetNetname() == "GND":
        x, y = mm(t.GetPosition().x), mm(t.GetPosition().y); r = mm(t.GetWidth(pcbnew.F_Cu)) / 2
        if x0 - r < x < x1 + r and y0 - r < y < y1 + r:
            print(f"GND via at ({x:.2f}, {y:.2f}) deleted"); b.Remove(t)
    elif t.GetClass() != "PCB_VIA":
        s, e = t.GetStart(), t.GetEnd()
        if any(x0 < mm(p.x) < x1 and y0 < mm(p.y) < y1 for p in (s, e)) or (min(mm(s.x), mm(e.x)) < x1 and max(mm(s.x), mm(e.x)) > x0 and min(mm(s.y), mm(e.y)) < y1 and max(mm(s.y), mm(e.y)) > y0 and abs(mm(s.y) - mm(e.y)) < 0.01 and y0 < mm(s.y) < y1):
            print(f"stays: {b.GetLayerName(t.GetLayer())} track {t.GetNetname()} ({mm(s.x):.2f}, {mm(s.y):.2f}) to ({mm(e.x):.2f}, {mm(e.y):.2f})")
b.Save(out)
