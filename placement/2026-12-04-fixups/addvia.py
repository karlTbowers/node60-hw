#!/usr/bin/env python3
"""addvia.py BOARD NET DIAM DRILL X,Y [X,Y ...] -- add through vias of one net. KiCad's Python."""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); net = b.FindNet(sys.argv[2]); assert net is not None
for p in sys.argv[5:]:
    x, y = map(float, p.split(',')); v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I_MM(x, y))
    v.SetWidth(pcbnew.FromMM(float(sys.argv[3]))); v.SetDrill(pcbnew.FromMM(float(sys.argv[4]))); v.SetNet(net)
    v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); b.Add(v); print('added via', sys.argv[2], x, y)
b.Save(sys.argv[1])
