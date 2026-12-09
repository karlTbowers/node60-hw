#!/usr/bin/env python3
"""add_zone.py BOARD OUT [--keep-islands] -- the GND flood on In2 (user, 2026-12-08): a zone PWR_GND_In2 over the
whole board with PWR_GND_In1's settings, priority 0, so every other pour on In2 (the battery nets, the outputs,
VBAT_FILT, the MCU's 1.1 V) cuts into it; PWR_VBAT_PROT_In2, which had priority 0 itself, goes to 1. A re-run
replaces the zone. Islands without a GND via are removed by the fill, as on the other GND pours
(--keep-islands leaves them in, to count them). The zone is not filled here: refill afterwards. KiCad's Python."""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); F = pcbnew.FromMM
lid = {b.GetLayerName(l): l for l in b.GetEnabledLayers().Seq()}; IN2 = lid["In2.Cu.PWR"]
src = None
for z in list(b.Zones()):
    if z.GetZoneName() == "PWR_GND_In2": b.Remove(z)
    elif z.GetZoneName() == "PWR_GND_In1": src = z
    elif z.GetZoneName() == "PWR_VBAT_PROT_In2" and z.GetAssignedPriority() == 0: z.SetAssignedPriority(1)
z = pcbnew.ZONE(b); z.SetLayer(IN2); z.SetNet(src.GetNet()); z.SetZoneName("PWR_GND_In2"); z.SetAssignedPriority(0)
o = src.Outline(); z.Outline().Append(o)
z.SetMinThickness(src.GetMinThickness()); z.SetPadConnection(src.GetPadConnection())
z.SetThermalReliefGap(src.GetThermalReliefGap()); z.SetThermalReliefSpokeWidth(src.GetThermalReliefSpokeWidth())
z.SetLocalClearance(F(0.25))            # the 2 oz rule asks 0.15 mm; 0.25 mm leaves fewer slivers between the signal tracks
z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_NEVER if "--keep-islands" in sys.argv else src.GetIslandRemovalMode())
z.SetIsFilled(False); b.Add(z)
for q in b.Zones():
    if not q.GetIsRuleArea() and q.IsOnLayer(IN2): print("  In2 pour", q.GetZoneName(), q.GetNetname(), "priority", q.GetAssignedPriority())
b.Save(sys.argv[2])
