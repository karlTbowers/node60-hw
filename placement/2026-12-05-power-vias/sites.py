#!/usr/bin/env python3
"""sites.py BOARD OUT.json -- power-pad via survey (2026-12-05): for each power pad (large caps, the output
switches, FETs, shunt, regulators, TVS, inductors' non-switching ends), count the vias in it today and find
legal sites for more 0.45/0.25 mm vias of its own net, centred in the pad with the whole via inside it.

A site: 0.20 mm from every other net's copper on every layer (tracks, vias, pads; pours on the outer layers;
the rules ask 0.10-0.15), hole 0.30 mm from every other hole (rule 0.25), 0.85 mm from T1S-class copper, not in a
rule area that forbids vias. Sites are taken greedily on a 0.05 mm raster, so a pad's count is a good lower
bound, not an optimum. Inner pours of other nets are allowed (KiCad clears an antipad); each site lists which
ones it cuts. KiCad's DRC judges the result. KiCad's Python."""
import sys, json, math, re, pcbnew
mm = pcbnew.ToMM; MM = pcbnew.FromMM
b = pcbnew.LoadBoard(sys.argv[1])
D, DR = 0.45, 0.25; R = D / 2
CU = [l for l in b.GetEnabledLayers().CuStack()]
OUTER = {pcbnew.F_Cu, pcbnew.B_Cu}
POWER = re.compile(r'(^|/)(GND|VBAT_\w+|VBAT_PROT|3V3_MAIN(_REG|_VCC)?|1V5_CORE(_REG)?|VDDAU_AON\w*|OUT[1-6]|SW_VDD|VBAT_FILT|1V1_MCU_V11|2V5_MCU_V25)$')
def is_power(n): return bool(POWER.search(n)) and not n.endswith('_SW')
PARTS = re.compile(r'^(U601|U701|U801|Q20[1-4]|R201|U301|U302|U303|D201|L201|L301|L302|C\d+)$')
def wanted(f):
    if not PARTS.match(f.GetReference()): return False
    if f.GetReference().startswith('C'):
        v = f.GetValue().replace('µ', 'u')
        m = re.match(r'([\d.]+)\s*(u|n|p)F', v)
        if not m: return False
        val = float(m.group(1)) * {'u': 1, 'n': 1e-3, 'p': 1e-6}[m.group(2)]
        return val >= 1.0
    return True
T1S = [t for t in b.GetTracks() if t.GetNetClassName().startswith('T1S')]
holes = [(mm(t.GetPosition().x), mm(t.GetPosition().y), mm(t.GetDrillValue()) / 2) for t in b.GetTracks() if t.GetClass() == 'PCB_VIA']
for f in b.Footprints():
    for p in f.Pads():
        if p.HasHole(): holes.append((mm(p.GetPosition().x), mm(p.GetPosition().y), mm(max(p.GetDrillSize().x, p.GetDrillSize().y)) / 2))
noVia = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowVias()]
pours = [z for z in b.Zones() if not z.GetIsRuleArea()]
items = list(b.GetTracks()) + [p for f in b.Footprints() for p in f.Pads()]
def clear_of_others(x, y, net, extra):
    pt = pcbnew.VECTOR2I(MM(x), MM(y)); circ = pcbnew.SHAPE_CIRCLE(pt, MM(R))
    for it in near(x, y):
        if it.GetNetname() == net: continue
        for l in CU:
            if not it.IsOnLayer(l): continue
            sh = it.GetEffectiveShape(l)
            if sh.Collide(circ, MM(0.20)): return False
    for t in T1S:
        if t.GetEffectiveShape().Collide(circ, MM(0.85)): return False
    for z in pours:
        if z.GetNetname() == net: continue
        for l in OUTER:
            if z.IsOnLayer(l) and z.GetFilledPolysList(l).Collide(pt, MM(R + 0.20)): return False
    for z in noVia:
        if z.Outline().Collide(pt, MM(R)): return False
    for hx, hy, hr in holes + extra:
        if math.hypot(hx - x, hy - y) < hr + DR / 2 + 0.30: return False
    return True
# bucket index
from collections import defaultdict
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
vias = [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA']
rows = []; new = []
for f in sorted(b.Footprints(), key=lambda f: f.GetReference()):
    if not wanted(f): continue
    for p in f.Pads():
        net = p.GetNetname()
        if not net or not is_power(net) or p.HasHole(): continue
        lay = pcbnew.B_Cu if p.IsOnLayer(pcbnew.B_Cu) else pcbnew.F_Cu
        shp = p.GetEffectiveShape(lay)
        have = [v for v in vias if v.GetNetname() == net and shp.Collide(pcbnew.VECTOR2I(v.GetPosition()), 0)]
        bb = p.GetBoundingBox(); x0, y0, x1, y1 = mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())
        got = []
        y = y0 + R
        while y <= y1 - R + 1e-6:
            x = x0 + R
            while x <= x1 - R + 1e-6:
                c = pcbnew.SHAPE_CIRCLE(pcbnew.VECTOR2I(MM(x), MM(y)), MM(R))
                inside = all(shp.Collide(pcbnew.VECTOR2I(MM(x + R * math.cos(a)), MM(y + R * math.sin(a))), 0) for a in [k * math.pi / 4 for k in range(8)])
                if inside and clear_of_others(x, y, net, new + got) and all(math.hypot(x - mm(v.GetPosition().x), y - mm(v.GetPosition().y)) >= 0.75 for v in have):
                    got.append((round(x, 3), round(y, 3), DR / 2))
                x += 0.05
            y += 0.05
        cuts = []
        for gx, gy, _ in got:
            pt = pcbnew.VECTOR2I(MM(gx), MM(gy))
            cuts.append(sorted({z.GetNetname().split('/')[-1] + '@' + b.GetLayerName(l)[:3] for z in pours if z.GetNetname() != net for l in CU if l not in OUTER and z.IsOnLayer(l) and z.GetFilledPolysList(l).Collide(pt, MM(R + 0.15))}))
        new += got
        rows.append({'ref': f.GetReference(), 'value': f.GetValue(), 'pad': p.GetNumber(), 'net': net, 'layer': b.GetLayerName(lay),
                     'size': [round(mm(p.GetSize().x), 2), round(mm(p.GetSize().y), 2)], 'vias_now': len(have),
                     'sites': [{'x': g[0], 'y': g[1], 'cuts': c} for g, c in zip(got, cuts)]})
json.dump(rows, open(sys.argv[2], 'w'), indent=1)
print('pads', len(rows), 'vias now', sum(r['vias_now'] for r in rows), 'new sites', sum(len(r['sites']) for r in rows))
