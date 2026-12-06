#!/usr/bin/env python3
"""grid.py BOARD OUT.kicad_pcb PITCH [--keep] -- OUT1-OUT6: a square grid of 0.45/0.25 mm OUT vias at PITCH mm,
phased on each connector's pin 1 (so all six cells share one lattice), wherever the via fits wholly inside the
output's F.Cu and B.Cu copper. With --keep the vias there today stay and the grid fills round them; without it
every OUT via goes except the three in the switch's OUT pins, and the grid replaces them.

A grid point is used when, as in P01's sites.py:
  - the via pad (0.45 mm) plus 0.10 mm lies inside the net's filled F.Cu and B.Cu copper;
  - 0.20 mm from other nets' copper on every layer (tracks, vias, pads) and from other nets' pours on F.Cu,
    B.Cu and In2 (inner planes In1, In3, In4 just get an antipad);
  - hole 0.30 mm from every other hole (rule 0.25), 0.35 mm-rule holes of the THT pins counted as holes;
  - 1.5 mm clear of the connector's pin-1 pad, so the pin keeps its spokes and hand soldering its heat;
  - not in a no-via rule area.
KiCad's Python."""
import sys, math, pcbnew
from collections import defaultdict
mm = pcbnew.ToMM; MM = pcbnew.FromMM
src, out, P = sys.argv[1], sys.argv[2], float(sys.argv[3]); keep = '--keep' in sys.argv
NEAR = float(sys.argv[sys.argv.index('--near') + 1]) if '--near' in sys.argv else None   # only grid points within NEAR mm of the switch's OUT pins
b = pcbnew.LoadBoard(src); CU = list(b.GetEnabledLayers().CuStack())
D, DR = 0.45, 0.25; R = D / 2
SW = {1: ('U601', '9,10,11', 'J904'), 2: ('U601', '6,7,8', 'J905'), 3: ('U701', '9,10,11', 'J906'),
      4: ('U701', '6,7,8', 'J907'), 5: ('U801', '9,10,11', 'J908'), 6: ('U801', '6,7,8', 'J909')}
FP = {f.GetReference(): f for f in b.GetFootprints()}; ALLT = list(b.GetTracks()); PADS = [p for f in FP.values() for p in f.Pads()]
VIAS = [t for t in ALLT if t.Type() == pcbnew.PCB_VIA_T]; gone = set(); NEW = []
pours = [z for z in b.Zones() if not z.GetIsRuleArea()]; noVia = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowVias()]
removed = added = 0
for k, (ref, nums, jref) in SW.items():
    net = f'/OUT{k}'; ni = b.FindNet(net)
    pinpads = [p for p in FP[ref].Pads() if p.GetNumber() in nums.split(',')]
    def in_pin(v): return any(p.GetEffectiveShape(pcbnew.B_Cu).Collide(pcbnew.VECTOR2I(v.GetPosition()), 0) for p in pinpads)
    if not keep:
        for v in [t for t in VIAS if t.GetNetname() == net and not in_pin(t)]:
            gone.add(v.m_Uuid.AsString()); removed += 1
    own = [z for z in pours if z.GetNetname() == net]
    fF = [z.GetFilledPolysList(pcbnew.F_Cu) for z in own if z.IsOnLayer(pcbnew.F_Cu)]
    fB = [z.GetFilledPolysList(pcbnew.B_Cu) for z in own if z.IsOnLayer(pcbnew.B_Cu)]
    j1 = [p for p in FP[jref].Pads() if p.GetNumber() == '1'][0]
    jx, jy = mm(j1.GetPosition().x), mm(j1.GetPosition().y); jr = max(mm(j1.GetSize(pcbnew.F_Cu).x), mm(j1.GetSize(pcbnew.F_Cu).y)) / 2
    others = [it for it in ALLT + PADS if it.GetNetname() != net and it.m_Uuid.AsString() not in gone]
    bk = defaultdict(list)
    for it in others:
        bb = it.GetBoundingBox()
        for i in range(int(mm(bb.GetLeft()) // 2), int(mm(bb.GetRight()) // 2) + 1):
            for j in range(int(mm(bb.GetTop()) // 2), int(mm(bb.GetBottom()) // 2) + 1): bk[(i, j)].append(it)
    holes = [(mm(t.GetPosition().x), mm(t.GetPosition().y), mm(t.GetDrillValue()) / 2) for t in VIAS if t.m_Uuid.AsString() not in gone] + [(x_, y_, DR / 2) for _, x_, y_ in NEW]
    holes += [(mm(p.GetPosition().x), mm(p.GetPosition().y), mm(max(p.GetDrillSize().x, p.GetDrillSize().y)) / 2) for p in PADS if p.HasHole()]
    bb = [z.GetBoundingBox() for z in own]
    X0, Y0 = min(mm(q.GetLeft()) for q in bb), min(mm(q.GetTop()) for q in bb)
    X1, Y1 = max(mm(q.GetRight()) for q in bb), max(mm(q.GetBottom()) for q in bb)
    i0, i1 = math.floor((X0 - jx) / P), math.ceil((X1 - jx) / P); j0, j1_ = math.floor((Y0 - jy) / P), math.ceil((Y1 - jy) / P)
    got = 0
    for i in range(i0, i1 + 1):
        for j in range(j0, j1_ + 1):
            x, y = jx + i * P, jy + j * P; pt = pcbnew.VECTOR2I(MM(x), MM(y))
            ring = [pcbnew.VECTOR2I(MM(x + (R + 0.1) * math.cos(a)), MM(y + (R + 0.1) * math.sin(a))) for a in [q * math.pi / 6 for q in range(12)]]
            if not all(any(fp.Contains(q) for fp in fF) for q in ring + [pt]): continue
            if not all(any(fp.Contains(q) for fp in fB) for q in ring + [pt]): continue
            if math.hypot(x - jx, y - jy) < jr + 1.5: continue
            if NEAR is not None and min(math.hypot(x - mm(p.GetPosition().x), y - mm(p.GetPosition().y)) for p in pinpads) > NEAR: continue
            circ = pcbnew.SHAPE_CIRCLE(pt, MM(R)); ok = True
            for it in bk[(int(x // 2), int(y // 2))] + [q for di in (-1, 0, 1) for dj in (-1, 0, 1) if (di or dj) for q in bk[(int(x // 2) + di, int(y // 2) + dj)]]:
                if any(it.IsOnLayer(l) and it.GetEffectiveShape(l).Collide(circ, MM(0.20)) for l in CU): ok = False; break
            if ok:
                for z in pours:
                    if z.GetNetname() != net and any(z.IsOnLayer(l) and z.GetFilledPolysList(l).Collide(pt, MM(R + 0.20)) for l in (pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In2_Cu)): ok = False; break
            if ok and any(z.Outline().Collide(pt, MM(R)) for z in noVia): ok = False
            if ok and any(math.hypot(hx - x, hy - y) < hr + DR / 2 + 0.30 for hx, hy, hr in holes): ok = False
            if not ok: continue
            NEW.append((net, x, y))
            holes.append((x, y, DR / 2)); got += 1
    added += got
    print(f'OUT{k}: {got} grid vias', flush=True)
for v in VIAS:
    if v.m_Uuid.AsString() in gone: b.Remove(v)
for net, x, y in NEW:
    v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y))); v.SetWidth(MM(D)); v.SetDrill(MM(DR)); v.SetNet(b.FindNet(net)); b.Add(v)
b.Save(out)
print('removed', removed, 'added', added)
