#!/usr/bin/env python3
"""shapes_to_zones.py BOARD LAYER NET_PREFIX -- turn each filled copper polygon (graphic shape with a net) on
LAYER whose net starts with NET_PREFIX into a zone of the same outline, net and layer, with the settings of
that net's F.Cu pour (PWR_<net>_F: priority, clearance, minimum width, pad connection, thermals), named
PWR_<net>_<layer tag>; the shapes are deleted. A zone keeps its clearances from other nets' pads, holes and
vias when filled; a graphic shape doesn't. KiCad's Python."""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); layer = b.GetLayerID(sys.argv[2]); prefix = sys.argv[3]
tag = sys.argv[2].split('.')[0]
zones = {z.GetZoneName(): z for z in b.Zones()}
for d in list(b.GetDrawings()):
    if d.GetClass() != 'PCB_SHAPE' or d.GetLayer() != layer or not d.GetNetname().startswith(prefix): continue
    net = d.GetNetname(); short = net.split('/')[-1]; ref = zones['PWR_%s_F' % short]
    z = pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(d.GetNet()); z.SetZoneName('PWR_%s_%s' % (short, tag))
    z.SetAssignedPriority(ref.GetAssignedPriority()); z.SetLocalClearance(ref.GetLocalClearance())
    z.SetMinThickness(ref.GetMinThickness()); z.SetPadConnection(ref.GetPadConnection())
    z.SetThermalReliefGap(ref.GetThermalReliefGap()); z.SetThermalReliefSpokeWidth(ref.GetThermalReliefSpokeWidth())
    z.SetIslandRemovalMode(ref.GetIslandRemovalMode())
    o = z.Outline(); o.RemoveAllContours(); o.NewOutline(); src = d.GetPolyShape().Outline(0)
    for i in range(src.PointCount()): o.Append(src.CPoint(i).x, src.CPoint(i).y)
    b.Add(z); b.Remove(d)
    print('zone', z.GetZoneName(), short, 'priority', z.GetAssignedPriority(), 'corners', src.PointCount())
b.Save(sys.argv[1])
