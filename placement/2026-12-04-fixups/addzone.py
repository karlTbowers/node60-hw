#!/usr/bin/env python3
"""addzone.py BOARD NAME LIKE_ZONE LAYER X,Y X,Y ... -- add a zone of LIKE_ZONE's net and settings (priority,
clearance, minimum width, pad connection, thermals, islands) with this outline on LAYER. KiCad's Python."""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); name, like, layer = sys.argv[2], sys.argv[3], b.GetLayerID(sys.argv[4])
ref = [z for z in b.Zones() if z.GetZoneName() == like][0]
z = pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(ref.GetNet()); z.SetZoneName(name)
for g, s in (('GetAssignedPriority', 'SetAssignedPriority'), ('GetLocalClearance', 'SetLocalClearance'), ('GetMinThickness', 'SetMinThickness'),
             ('GetPadConnection', 'SetPadConnection'), ('GetThermalReliefGap', 'SetThermalReliefGap'),
             ('GetThermalReliefSpokeWidth', 'SetThermalReliefSpokeWidth'), ('GetIslandRemovalMode', 'SetIslandRemovalMode')):
    getattr(z, s)(getattr(ref, g)())
o = z.Outline(); o.RemoveAllContours(); o.NewOutline()
for p in sys.argv[5:]:
    x, y = map(float, p.split(',')); o.Append(pcbnew.FromMM(x), pcbnew.FromMM(y))
b.Add(z); b.Save(sys.argv[1]); print('zone', name, ref.GetNetname(), sys.argv[4], len(sys.argv) - 5, 'corners')
