import pcbnew, json, sys, collections
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM; r = lambda v: round(mm(v), 4)
out = {'tracks': [], 'vias': [], 'pads': [], 'other': [], 'fills': [], 'areas': []}
for t in b.GetTracks():
    c = t.GetClass()
    if c == 'PCB_VIA':
        p = t.GetPosition(); out['vias'].append([t.GetNetname(), r(p.x), r(p.y), r(t.GetWidth(pcbnew.B_Cu)), r(t.GetDrillValue())])
    else:
        row = [t.GetNetname(), r(t.GetStart().x), r(t.GetStart().y), r(t.GetEnd().x), r(t.GetEnd().y), r(t.GetWidth()), c, b.GetLayerName(t.GetLayer())]
        (out['tracks'] if t.GetLayer() == pcbnew.B_Cu else out['other']).append(row)
for f in b.GetFootprints():
    for p in f.Pads():
        if p.IsOnLayer(pcbnew.B_Cu):
            bb = p.GetBoundingBox(); out['pads'].append([f.GetReference(), p.GetNumber(), p.GetNetname(), r(bb.GetLeft()), r(bb.GetTop()), r(bb.GetRight()), r(bb.GetBottom()), r(p.GetPosition().x), r(p.GetPosition().y)])
for z in b.Zones():
    if z.GetIsRuleArea():
        if z.IsOnLayer(pcbnew.B_Cu):
            o = z.Outline(); out['areas'].append([z.GetZoneName(), [[r(o.CVertex(i).x), r(o.CVertex(i).y)] for i in range(o.TotalVertices())]])
        continue
    if not z.IsOnLayer(pcbnew.B_Cu): continue
    ps = z.GetFilledPolysList(pcbnew.B_Cu)
    for i in range(ps.OutlineCount()):
        o = ps.Outline(i); pts = [[r(o.CPoint(j).x), r(o.CPoint(j).y)] for j in range(o.PointCount())]
        holes = []
        for h in range(ps.HoleCount(i)):
            hh = ps.Hole(i, h); holes.append([[r(hh.CPoint(j).x), r(hh.CPoint(j).y)] for j in range(hh.PointCount())])
        out['fills'].append([z.GetNetname(), z.GetZoneName(), pts, holes])
json.dump(out, open(sys.argv[2], 'w'))
print(len(out['tracks']), 'B.Cu tracks', len(out['other']), 'other', len(out['vias']), 'vias', len(out['pads']), 'pads', len(out['fills']), 'fill polys', [a[0] for a in out['areas']])
print(collections.Counter(f[0] for f in out['fills']))
