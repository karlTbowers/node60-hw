"""Minimal reproduction: a diff_pair_gap rule limited to a rule area is applied, or silently not applied,
depending on which segment of the pair DRC visits first.

    kicad-python make.py OUTDIR     writes OUTDIR/{a,b}/dp.kicad_pcb, dp.kicad_pro, dp.kicad_dru

Both boards hold the same copper: a coupled stretch of DP_P/DP_N at a 0.30 mm gap inside the rule area COUPLED
(the rule asks 0.14..0.16 mm there), and one more DP_P segment outside the area. In (a) the stretch inside the
area is on F.Cu and the extra segment on B.Cu; in (b) the layers are swapped. Tracks are saved sorted by net and
layer, so in (a) the first DP_P segment is the one inside the area and in (b) the one outside.
"""
import json, os, sys
import pcbnew
F = pcbnew.FromMM
DRU = """(version 1)
(rule "coupled gap"
	(condition "A.inDiffPair('DP') && A.intersectsArea('COUPLED')")
	(constraint diff_pair_gap (min 0.14mm) (opt 0.15mm) (max 0.16mm)))
"""
def build(path, inside, outside):
    b = pcbnew.BOARD()
    b.SetCopperLayerCount(2)
    nets = {}
    for name in ("DP_P", "DP_N"):
        n = pcbnew.NETINFO_ITEM(b, name); b.Add(n); nets[name] = n
    def seg(net, layer, x0, y0, x1, y1):
        t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(F(x0), F(y0))); t.SetEnd(pcbnew.VECTOR2I(F(x1), F(y1)))
        t.SetWidth(F(0.2)); t.SetLayer(layer); t.SetNet(nets[net]); b.Add(t)
    # the coupled stretch, 10 mm long, gap 0.30 mm (centres 0.50 mm apart), inside the area
    seg("DP_P", inside, 100, 100.0, 110, 100.0)
    seg("DP_N", inside, 100, 100.5, 110, 100.5)
    # one more DP_P segment, far outside the area, on the other layer
    seg("DP_P", outside, 100, 120.0, 110, 120.0)
    z = pcbnew.ZONE(b); z.SetIsRuleArea(True); z.SetZoneName("COUPLED")
    ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu); z.SetLayerSet(ls)
    for f in (z.SetDoNotAllowTracks, z.SetDoNotAllowVias, z.SetDoNotAllowPads, z.SetDoNotAllowZoneFills, z.SetDoNotAllowFootprints): f(False)
    o = z.Outline(); o.NewOutline()
    for x, y in ((98, 98), (112, 98), (112, 103), (98, 103)): o.Append(F(x), F(y))
    b.Add(z)
    # board outline
    for (x0, y0, x1, y1) in ((90, 90, 120, 90), (120, 90, 120, 130), (120, 130, 90, 130), (90, 130, 90, 90)):
        s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetStart(pcbnew.VECTOR2I(F(x0), F(y0))); s.SetEnd(pcbnew.VECTOR2I(F(x1), F(y1)))
        s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(F(0.1)); b.Add(s)
    os.makedirs(path, exist_ok=True)
    b.Save(os.path.join(path, "dp.kicad_pcb"))
    open(os.path.join(path, "dp.kicad_dru"), "w").write(DRU)
build(os.path.join(sys.argv[1], "a"), pcbnew.F_Cu, pcbnew.B_Cu)
build(os.path.join(sys.argv[1], "b"), pcbnew.B_Cu, pcbnew.F_Cu)
