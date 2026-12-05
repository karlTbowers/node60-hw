#!/usr/bin/env python3
"""addarea.py BOARD NAME:LAYERS:X0,Y0,X1,Y1[:notracks] ... -- add named rule areas (keep-out flags off
unless :notracks) with scripts/draw_rule_areas.py's rule_area(). KiCad's Python."""
import sys, pcbnew
sys.path.insert(0, '/Users/karl/Dev/node60-hw/scripts')
from draw_rule_areas import rule_area
b = pcbnew.LoadBoard(sys.argv[1])
for spec in sys.argv[2:]:
    f = spec.split(':'); name, layers, box = f[:3]; nt = len(f) > 3 and f[3] == 'notracks'
    for z in list(b.Zones()):
        if z.GetIsRuleArea() and z.GetZoneName() == name: b.Delete(z)
    rule_area(b, name, layers.split('+'), tuple(float(v) for v in box.split(',')), no_tracks=nt)
    print('added', name, layers, box, 'tracks not allowed' if nt else '')
b.Save(sys.argv[1])
