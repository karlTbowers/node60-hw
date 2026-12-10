#!/usr/bin/env python3
"""trial.py BOARD OUT -- board-only trial of a bead position on U501's VDDA (pin 29). No schematic change:
the new net and footprint exist only on OUT, so schematic parity will complain; DRC is what the trial is for.
  island net VDDA_PHY: U501 pad 29, C506 pad 1, C507 pad 1, the pin's B.Cu tracks, both pads' vias
  FB501 (0603, top side) between the island and a new 3V3_MAIN via east of the PHY
KiCad's Python, from the repo root."""
import sys, pcbnew
MM, mm = pcbnew.FromMM, pcbnew.ToMM
b = pcbnew.LoadBoard(sys.argv[1])
net = pcbnew.NETINFO_ITEM(b, "/T1S/VDDA_PHY"); b.Add(net)
v33 = b.FindNet("3V3_MAIN")
def near(p, x, y, r=0.05): return abs(mm(p.x) - x) < r and abs(mm(p.y) - y) < r
for ref, num in (("U501", "29"), ("C506", "1"), ("C507", "1")):
    for p in b.FindFootprintByReference(ref).Pads():
        if p.GetNumber() == num: p.SetNet(net)
for t in b.GetTracks():
    if t.GetNetname() != "3V3_MAIN": continue
    if t.GetClass() == "PCB_VIA":
        if near(t.GetPosition(), 157.05, 42.62) or near(t.GetPosition(), 158.03, 42.62): t.SetNet(net)
    elif 155.7 <= mm(t.GetStart().x) <= 157.1 and 40.9 <= mm(t.GetStart().y) <= 42.7: t.SetNet(net)
def track(layer, pts, w, n):
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetLayer(b.GetLayerID(layer)); t.SetWidth(MM(w)); t.SetNet(n)
        t.SetStart(pcbnew.VECTOR2I(MM(x1), MM(y1))); t.SetEnd(pcbnew.VECTOR2I(MM(x2), MM(y2))); b.Add(t)
track("B.Cu", [(157.05, 42.62), (158.03, 42.62)], 0.25, net)
def via(x, y, n):
    v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y))); v.SetWidth(pcbnew.F_Cu, MM(0.45)); v.SetDrill(MM(0.25))
    v.SetNet(n); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); b.Add(v)
# The top side is no place for it: J903's and J912's courtyards cover it north of y 43.9, and south of that
# lies the T1S trunk's corridor. The one free 0402 spot on the bottom is 6 mm east of pin 29.
fp = pcbnew.FootprintLoad("lib/dropout-kicad-library/footprints/DropOut_Resistor_SMD.pretty", "R_0402_1005Metric")
fp.SetReference("FB501"); fp.SetValue("0R / bead"); b.Add(fp)
fp.SetLayerAndFlip(pcbnew.B_Cu); fp.SetPosition(pcbnew.VECTOR2I(MM(163.9), MM(43.3)))
pads = sorted(fp.Pads(), key=lambda p: p.GetPosition().x)
pads[0].SetNet(net); pads[1].SetNet(v33)
x1, x2 = mm(pads[0].GetPosition().x), mm(pads[1].GetPosition().x)
track("F.Cu", [(157.05, 42.62), (158.03, 42.62), (158.4, 42.25), (162.6, 42.25), (163.0, 42.65), (163.0, 43.3)], 0.3, net)
via(163.0, 43.3, net); track("B.Cu", [(163.0, 43.3), (x1, 43.3)], 0.25, net)
track("B.Cu", [(x2, 43.3), (164.95, 43.3)], 0.25, v33); via(164.95, 43.3, v33)
print(f"FB501 0402 on the bottom at (163.9, 43.3), pads at x {x1:.3f} and {x2:.3f}; island via (163.0, 43.3); new 3V3_MAIN via (164.95, 43.3)")
b.Save(sys.argv[2])
