#!/usr/bin/env python3
"""regrid.py BOARD OUT.json REF:PAD[,REF:PAD...] -- for each named pad, how many vias of its own net fit on a
straight grid inside it if today's own-net vias in the pad are taken out, for three via sizes (0.35/0.20,
0.45/0.25, 0.60/0.30). A point is legal as in sites.py (0.20 mm from other nets' copper on every layer, other
nets' pours on the outer layers, hole 0.30 mm from other holes, 0.85 mm from T1S copper, no no-via rule area);
grid pitch = drill + 0.30 mm (hole gap 0.30, rule 0.25), via centre inside the pad (as the hand-placed ones). The best grid over offsets
(0.05 mm steps) is kept. KiCad's Python."""
import sys, json, math, pcbnew
from collections import defaultdict
mm = pcbnew.ToMM; MM = pcbnew.FromMM
b = pcbnew.LoadBoard(sys.argv[1]); want = [s.split(':') for s in sys.argv[3].split(',')]
CU = list(b.GetEnabledLayers().CuStack()); OUTER = {pcbnew.F_Cu, pcbnew.B_Cu}
T1S = [t for t in b.GetTracks() if t.GetNetClassName().startswith('T1S')]
pours = [z for z in b.Zones() if not z.GetIsRuleArea()]; noVia = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowVias()]
items = list(b.GetTracks()) + [p for f in b.Footprints() for p in f.Pads()]
B = defaultdict(list)
for it in items:
    bb = it.GetBoundingBox()
    for i in range(int(mm(bb.GetLeft()) // 2), int(mm(bb.GetRight()) // 2) + 1):
        for j in range(int(mm(bb.GetTop()) // 2), int(mm(bb.GetBottom()) // 2) + 1): B[(i, j)].append(it)
def near(x, y):
    s = set(); out = []
    for i in (int(x // 2) - 1, int(x // 2), int(x // 2) + 1):
        for j in (int(y // 2) - 1, int(y // 2), int(y // 2) + 1):
            for it in B[(i, j)]:
                if id(it) not in s: s.add(id(it)); out.append(it)
    return out
SIZES = [(0.35, 0.20), (0.45, 0.25), (0.60, 0.30)]
res = []
for ref, num in want:
    f = b.FindFootprintByReference(ref); p = [q for q in f.Pads() if q.GetNumber() == num][0]; net = p.GetNetname()
    lay = pcbnew.B_Cu if p.IsOnLayer(pcbnew.B_Cu) else pcbnew.F_Cu; shp = p.GetEffectiveShape(lay)
    own = [v for v in b.GetTracks() if v.GetClass() == 'PCB_VIA' and v.GetNetname() == net and shp.Collide(pcbnew.VECTOR2I(v.GetPosition()), 0)]
    ownid = {v.m_Uuid.AsString() for v in own}
    holes = [(mm(t.GetPosition().x), mm(t.GetPosition().y), mm(t.GetDrillValue()) / 2) for t in b.GetTracks() if t.GetClass() == 'PCB_VIA' and t.m_Uuid.AsString() not in ownid]
    holes += [(mm(q.GetPosition().x), mm(q.GetPosition().y), mm(max(q.GetDrillSize().x, q.GetDrillSize().y)) / 2) for g in b.Footprints() for q in g.Pads() if q.HasHole()]
    bb = p.GetBoundingBox(); x0, y0, x1, y1 = mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())
    out = {'ref': ref, 'pad': num, 'net': net, 'size': [round(mm(p.GetSize().x), 2), round(mm(p.GetSize().y), 2)],
           'vias_now': len(own), 'now_sizes': sorted({(round(mm(v.GetWidth(pcbnew.F_Cu)), 2), round(mm(v.GetDrillValue()), 2)) for v in own}), 'grids': []}
    for D, DR in SIZES:
        R = D / 2; ok = {}
        nx, ny = int((x1 - x0) / 0.05) + 1, int((y1 - y0) / 0.05) + 1
        for i in range(nx):
            for j in range(ny):
                x, y = x0 + i * 0.05, y0 + j * 0.05; pt = pcbnew.VECTOR2I(MM(x), MM(y))
                if not shp.Collide(pt, 0): continue  # centre in the pad; the via may reach past its edge into own-net copper
                circ = pcbnew.SHAPE_CIRCLE(pt, MM(R)); good = True
                for it in near(x, y):
                    if it.GetNetname() == net: continue
                    if any(it.IsOnLayer(l) and it.GetEffectiveShape(l).Collide(circ, MM(0.20)) for l in CU): good = False; break
                if good and any(t.GetEffectiveShape().Collide(circ, MM(0.85)) for t in T1S): good = False
                if good and any(z.GetNetname() != net and z.IsOnLayer(l) and z.GetFilledPolysList(l).Collide(pt, MM(R + 0.20)) for z in pours for l in OUTER): good = False
                if good and any(z.Outline().Collide(pt, MM(R)) for z in noVia): good = False
                if good and any(math.hypot(hx - x, hy - y) < hr + DR / 2 + 0.30 for hx, hy, hr in holes): good = False
                if good: ok[(i, j)] = (round(x, 3), round(y, 3))
        pitch = DR + 0.30; k = round(pitch / 0.05); best = []
        for ox in range(k):
            for oy in range(k):
                pts = [ok[(i, j)] for i in range(ox, nx, k) for j in range(oy, ny, k) if (i, j) in ok]
                if len(pts) > len(best): best = pts
        out['grids'].append({'via': [D, DR], 'pitch': round(pitch, 2), 'count': len(best), 'points': best})
        print(ref, num, net.split('/')[-1], 'now', len(own), out['now_sizes'], '| grid', D, DR, 'pitch', round(pitch, 2), '->', len(best), flush=True)
    res.append(out)
json.dump(res, open(sys.argv[2], 'w'), indent=1)
