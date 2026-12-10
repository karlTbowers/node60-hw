#!/usr/bin/env python3
"""open_planes.py BOARD [OUT] -- plane openings under the T1S line, to take capacitance off it.

Draws rule areas that keep zone fill out (nothing else), named T1S_OPEN_*; a second run replaces them.
  pins   all four inner layers, a circle PIN_GAP from the pad edge of each T1S connector pin (J903, J912)
  caps   In1 under C511 and C512 (top side): each capacitor's two pads and the body between, plus MARGIN
  relay  In4 under K501's six line pads and pad 2 of R516 to R519 (bottom side), each pad plus MARGIN
Refill the zones afterwards (drc.sh does). KiCad's Python."""
import math, sys, pcbnew
mm, MM = pcbnew.ToMM, pcbnew.FromMM
PIN_GAP, MARGIN = 0.8, 0.3
INNER = ("In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu")
LINE = ("/T1S_P", "/T1S_N", "/T1S/T1S_P_END", "/T1S/T1S_N_END", "/T1S/T1S_P_DROP", "/T1S/T1S_N_DROP")

def area(board, name, layers, pts):
    z = pcbnew.ZONE(board); z.SetZoneName(name); z.SetIsRuleArea(True)
    ls = pcbnew.LSET()
    for l in layers: ls.AddLayer(board.GetLayerID(l))
    z.SetLayerSet(ls)
    z.SetDoNotAllowTracks(False); z.SetDoNotAllowVias(False); z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False); z.SetDoNotAllowZoneFills(True)
    o = z.Outline(); o.RemoveAllContours(); o.NewOutline()
    for x, y in pts: o.Append(MM(x), MM(y))
    board.Add(z); return z

def box_of(pads, m):
    bbs = [p.GetBoundingBox() for p in pads]
    x0 = min(mm(b.GetLeft()) for b in bbs) - m; y0 = min(mm(b.GetTop()) for b in bbs) - m
    x1 = max(mm(b.GetRight()) for b in bbs) + m; y1 = max(mm(b.GetBottom()) for b in bbs) + m
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], (round(x0, 3), round(y0, 3), round(x1, 3), round(y1, 3))

b = pcbnew.LoadBoard(sys.argv[1]); out = sys.argv[2] if len(sys.argv) > 2 else sys.argv[1]
for z in [z for z in b.Zones() if z.GetIsRuleArea() and z.GetZoneName().startswith("T1S_OPEN_")]: b.Remove(z)
fp = b.FindFootprintByReference
for ref in ("J903", "J912"):
    for p in fp(ref).Pads():
        if p.GetNetname() in LINE:
            x, y, r = mm(p.GetPosition().x), mm(p.GetPosition().y), mm(p.GetSize().x) / 2 + PIN_GAP
            area(b, f"T1S_OPEN_{ref}_{p.GetNumber()}", INNER, [(x + r * math.cos(2 * math.pi * k / 48), y + r * math.sin(2 * math.pi * k / 48)) for k in range(48)])
            print(f"T1S_OPEN_{ref}_{p.GetNumber()}: In1 to In4, circle r {r:.2f} at ({x:.2f}, {y:.2f})")
for ref in ("C511", "C512"):
    pts, bx = box_of(list(fp(ref).Pads()), MARGIN); area(b, f"T1S_OPEN_{ref}", ("In1.Cu",), pts); print(f"T1S_OPEN_{ref}: In1, box {bx}")
for ref, nums in (("K501", None), ("R516", ("2",)), ("R517", ("2",)), ("R518", ("2",)), ("R519", ("2",))):
    for p in fp(ref).Pads():
        if p.GetNetname() in LINE and (nums is None or p.GetNumber() in nums):
            pts, bx = box_of([p], MARGIN); area(b, f"T1S_OPEN_{ref}_{p.GetNumber()}", ("In4.Cu",), pts); print(f"T1S_OPEN_{ref}_{p.GetNumber()}: In4, box {bx}")
b.Save(out)
