#!/usr/bin/env python3
"""widen.py BOARD OUT.json [--skip SKIP.json] -- widen to 0.15 mm every track under 0.15 mm that doesn't touch
ESCAPE_U401/ESCAPE_U501 (the board rule's condition), except the uuids in SKIP.json; write what was widened
(uuid, net, layer, ends) to OUT.json. KiCad's Python."""
import sys, json, pcbnew
mm = pcbnew.ToMM; b = pcbnew.LoadBoard(sys.argv[1])
skip = set(json.load(open(sys.argv[sys.argv.index('--skip') + 1]))) if '--skip' in sys.argv else set()
areas = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetZoneName() in ('ESCAPE_U401', 'ESCAPE_U501')]
def touches(t):
    sh = t.GetEffectiveShape()
    for z in areas:
        if not any(z.IsOnLayer(l) for l in (t.GetLayer(),)): continue
        poly = z.Outline()
        for i in range(poly.OutlineCount()):
            if sh.Collide(poly.Outline(i), 0) or poly.Contains(t.GetStart()) : return True
    return False
out = []
for t in b.GetTracks():
    if t.GetClass() == 'PCB_TRACK' and mm(t.GetWidth()) < 0.149 and not touches(t):
        u = t.m_Uuid.AsString()
        if u in skip: continue
        t.SetWidth(pcbnew.FromMM(0.15))
        out.append({'uuid': u, 'net': t.GetNetname(), 'layer': b.GetLayerName(t.GetLayer()),
                    'a': [round(mm(t.GetStart().x), 3), round(mm(t.GetStart().y), 3)], 'b': [round(mm(t.GetEnd().x), 3), round(mm(t.GetEnd().y), 3)]})
json.dump(out, open(sys.argv[2], 'w'), indent=1); print('widened', len(out)); b.Save(sys.argv[1])
