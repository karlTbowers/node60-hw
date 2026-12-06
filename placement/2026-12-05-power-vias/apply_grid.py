#!/usr/bin/env python3
"""apply_grid.py BOARD REGRID.json REF:PAD:DRILL[,...] -- replace the own-net vias in each named pad with
regrid.py's grid for that via size (drill 0.20, 0.25 or 0.30). KiCad's Python."""
import sys, json, pcbnew
mm = pcbnew.ToMM; MM = pcbnew.FromMM
b = pcbnew.LoadBoard(sys.argv[1]); G = {}
for f in sys.argv[2].split(','):
    for r in json.load(open(f)): G[(r['ref'], r['pad'])] = r
for spec in sys.argv[3].split(','):
    ref, pad, dr = spec.split(':'); r = G[(ref, pad)]; g = [x for x in r['grids'] if abs(x['via'][1] - float(dr)) < 1e-6][0]
    fp = b.FindFootprintByReference(ref); p = [q for q in fp.Pads() if q.GetNumber() == pad][0]; net = p.GetNetname()
    shp = p.GetEffectiveShape(pcbnew.B_Cu if p.IsOnLayer(pcbnew.B_Cu) else pcbnew.F_Cu)
    old = [v for v in b.GetTracks() if v.GetClass() == 'PCB_VIA' and v.GetNetname() == net and shp.Collide(pcbnew.VECTOR2I(v.GetPosition()), 0)]
    for v in old: b.Remove(v)
    n = b.FindNet(net)
    for x, y in g['points']:
        v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I_MM(x, y)); v.SetWidth(MM(g['via'][0])); v.SetDrill(MM(g['via'][1])); v.SetNet(n); b.Add(v)
    print(ref, pad, net.split('/')[-1], 'vias', len(old), '->', len(g['points']), g['via'])
b.Save(sys.argv[1])
