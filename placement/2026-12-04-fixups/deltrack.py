#!/usr/bin/env python3
"""deltrack.py BOARD NET LAYER X0,Y0:X1,Y1 [...] -- delete the tracks of NET on LAYER with these end points
(either order, within 0.01 mm). KiCad's Python."""
import sys, math, pcbnew
mm = pcbnew.ToMM; b = pcbnew.LoadBoard(sys.argv[1]); net, layer = sys.argv[2], b.GetLayerID(sys.argv[3])
def near(p, q): return math.hypot(mm(p.x) - q[0], mm(p.y) - q[1]) < 0.01
tracks = list(b.GetTracks()); gone = []
for spec in sys.argv[4:]:
    a, e = [tuple(map(float, s.split(','))) for s in spec.split(':')]
    hit = [t for t in tracks if t.GetClass() == 'PCB_TRACK' and t.GetNetname() == net and t.GetLayer() == layer
           and ((near(t.GetStart(), a) and near(t.GetEnd(), e)) or (near(t.GetStart(), e) and near(t.GetEnd(), a)))]
    assert len(hit) == 1, (spec, len(hit)); gone.append(hit[0]); print('deleted', net, sys.argv[3], a, '->', e)
for t in gone: b.Remove(t)
b.Save(sys.argv[1])
