import sys, pcbnew
# zoom.py BOARD X0,Y0,X1,Y1 LAYER OUT.svg -- one copper layer, every net's fill and pads, OUT nets coloured
b = pcbnew.LoadBoard(sys.argv[1]); x0, y0, x1, y1 = map(float, sys.argv[2].split(',')); L = b.GetLayerID(sys.argv[3]); mm = lambda v: v / 1e6
def col(n):
    if '/OUT' in n: return '#e07b39'
    if n == 'GND': return '#3d6e3d'
    if 'VBAT' in n: return '#8c3b8c'
    return '#4a6fa5'
def path(sp):
    o = []
    for i in range(sp.OutlineCount()):
        for ring in [sp.Outline(i)] + [sp.Hole(i, h) for h in range(sp.HoleCount(i))]:
            o.append('M' + ' L'.join(f'{mm(ring.CPoint(j).x):.3f},{mm(ring.CPoint(j).y):.3f}' for j in range(ring.PointCount())) + ' Z')
    return ' '.join(o)
s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0} {y0} {x1-x0} {y1-y0}" width="{(x1-x0)*100:.0f}" height="{(y1-y0)*100:.0f}"><rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" fill="#111"/>']
for z in sorted([z for z in b.Zones() if not z.GetIsRuleArea() and z.IsOnLayer(L)], key=lambda z: z.GetAssignedPriority()):
    s.append(f'<path d="{path(z.GetFilledPolysList(L))}" fill="{col(z.GetNetname())}" fill-opacity="0.85" fill-rule="evenodd"/>')
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_TRACE_T and t.GetLayer() == L:
        s.append(f'<line x1="{mm(t.GetStart().x)}" y1="{mm(t.GetStart().y)}" x2="{mm(t.GetEnd().x)}" y2="{mm(t.GetEnd().y)}" stroke="{col(t.GetNetname())}" stroke-width="{mm(t.GetWidth())}" stroke-linecap="round"/>')
for f in b.GetFootprints():
    for p in f.Pads():
        if p.IsOnLayer(L) and x0 - 3 < mm(p.GetPosition().x) < x1 + 3 and y0 - 3 < mm(p.GetPosition().y) < y1 + 3:
            s.append(f'<path d="{path(p.GetEffectivePolygon(L, pcbnew.ERROR_INSIDE))}" fill="{col(p.GetNetname())}" stroke="#fff" stroke-width="0.02"/>')
for v in b.GetTracks():
    if v.Type() == pcbnew.PCB_VIA_T and x0 < mm(v.GetPosition().x) < x1 and y0 < mm(v.GetPosition().y) < y1:
        s.append(f'<circle cx="{mm(v.GetPosition().x)}" cy="{mm(v.GetPosition().y)}" r="{mm(v.GetWidth(L))/2}" fill="{col(v.GetNetname())}" stroke="#fff" stroke-width="0.02"/><circle cx="{mm(v.GetPosition().x)}" cy="{mm(v.GetPosition().y)}" r="{mm(v.GetDrillValue())/2}" fill="#000"/>')
s.append('</svg>'); open(sys.argv[4], 'w').write('\n'.join(s))
