#!/usr/bin/env python3
"""outmap.py BOARD OUTPREFIX -- one SVG per OUT net: its filled copper on F.Cu (red), In2 (orange), B.Cu (blue)
overlaid, other nets' vias and THT holes grey, its own vias white with black ring, pads outlined. KiCad's Python."""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); pre = sys.argv[2]; mm = lambda v: v / 1e6
COL = {pcbnew.F_Cu: ('#d62728', 0.30), pcbnew.In2_Cu: ('#ff9f1c', 0.35), pcbnew.B_Cu: ('#1f77b4', 0.30)}
def poly_paths(sp):
    out = []
    for i in range(sp.OutlineCount()):
        for ring in [sp.Outline(i)] + [sp.Hole(i, h) for h in range(sp.HoleCount(i))]:
            pts = [ring.CPoint(j) for j in range(ring.PointCount())]
            out.append('M' + ' L'.join(f'{mm(p.x):.3f},{mm(p.y):.3f}' for p in pts) + ' Z')
    return ' '.join(out)
for k in range(1, 7):
    n = f'/OUT{k}'
    zs = [z for z in b.Zones() if z.GetNetname() == n and not z.GetIsRuleArea()]
    bbs = [z.GetBoundingBox() for z in zs]
    x0 = min(mm(q.GetLeft()) for q in bbs) - 1.5; y0 = min(mm(q.GetTop()) for q in bbs) - 1.5
    x1 = max(mm(q.GetRight()) for q in bbs) + 1.5; y1 = max(mm(q.GetBottom()) for q in bbs) + 1.5
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0} {y0} {x1-x0} {y1-y0}" width="{(x1-x0)*40:.0f}" height="{(y1-y0)*40:.0f}">',
         f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" fill="#111"/>']
    for L in (pcbnew.B_Cu, pcbnew.In2_Cu, pcbnew.F_Cu):
        for z in zs:
            if z.IsOnLayer(L):
                c, a = COL[L]; s.append(f'<path d="{poly_paths(z.GetFilledPolysList(L))}" fill="{c}" fill-opacity="{a}" fill-rule="evenodd" stroke="{c}" stroke-width="0.05"/>')
    for t in b.GetTracks():
        if t.Type() == pcbnew.PCB_TRACE_T and t.GetNetname() == n:
            c = COL.get(t.GetLayer(), ('#fff', 1))[0]
            s.append(f'<line x1="{mm(t.GetStart().x)}" y1="{mm(t.GetStart().y)}" x2="{mm(t.GetEnd().x)}" y2="{mm(t.GetEnd().y)}" stroke="{c}" stroke-width="{mm(t.GetWidth())}"/>')
    for f in b.GetFootprints():
        for p in f.Pads():
            x, y = mm(p.GetPosition().x), mm(p.GetPosition().y)
            if not (x0 < x < x1 and y0 < y < y1): continue
            sh = p.GetEffectivePolygon(p.GetLayerSet().Seq()[0] if p.GetLayerSet().Seq() else pcbnew.F_Cu, pcbnew.ERROR_INSIDE)
            own = p.GetNetname() == n
            s.append(f'<path d="{poly_paths(sh)}" fill="none" stroke="{"#fff" if own else "#777"}" stroke-width="0.05"/>')
            if p.HasHole(): s.append(f'<circle cx="{x}" cy="{y}" r="{mm(p.GetDrillSizeX())/2}" fill="#000" stroke="#999" stroke-width="0.04"/>')
    for v in b.GetTracks():
        if v.Type() != pcbnew.PCB_VIA_T: continue
        x, y = mm(v.GetPosition().x), mm(v.GetPosition().y)
        if not (x0 < x < x1 and y0 < y < y1): continue
        own = v.GetNetname() == n
        s.append(f'<circle cx="{x}" cy="{y}" r="{mm(v.GetWidth(pcbnew.F_Cu))/2}" fill="{"#fff" if own else "#666"}" stroke="#000" stroke-width="0.04"/><circle cx="{x}" cy="{y}" r="{mm(v.GetDrillValue())/2}" fill="#000"/>')
    s.append(f'<text x="{x0+0.5}" y="{y0+1.4}" font-size="1.2" fill="#fff" font-family="Helvetica">OUT{k}: F.Cu red, In2 orange, B.Cu blue; own vias white</text></svg>')
    open(f'{pre}{k}.svg', 'w').write('\n'.join(s))
    print('OUT', k, 'window', round(x0, 2), round(y0, 2), round(x1, 2), round(y1, 2))
