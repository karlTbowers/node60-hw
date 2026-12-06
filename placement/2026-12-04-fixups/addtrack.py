#!/usr/bin/env python3
"""addtrack.py BOARD NET LAYER WIDTH X0,Y0 X1,Y1 [X2,Y2 ...] -- add one track path (segments joining the
points in order) on one layer and net. KiCad's Python."""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); net = b.FindNet(sys.argv[2]); layer = b.GetLayerID(sys.argv[3]); w = pcbnew.FromMM(float(sys.argv[4]))
assert net is not None, 'no net ' + sys.argv[2]
pts = [tuple(float(v) for v in p.split(',')) for p in sys.argv[5:]]
for a, e in zip(pts, pts[1:]):
    t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I_MM(*a)); t.SetEnd(pcbnew.VECTOR2I_MM(*e))
    t.SetWidth(w); t.SetLayer(layer); t.SetNet(net); b.Add(t)
    print('added', sys.argv[2], sys.argv[3], sys.argv[4], a, '->', e)
b.Save(sys.argv[1])
