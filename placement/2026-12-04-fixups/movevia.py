#!/usr/bin/env python3
"""movevia.py BOARD X,Y [NEWX,NEWY [STUB_WIDTH LAYER FROMX,FROMY]] -- delete the via at X,Y (within 0.02 mm);
with NEWX,NEWY put a via of the same size and net there, and with a stub width, layer and start point a
track from that point to the new via. KiCad's Python."""
import sys, math, pcbnew
mm = pcbnew.ToMM; b = pcbnew.LoadBoard(sys.argv[1]); x, y = map(float, sys.argv[2].split(','))
v = [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA' and math.hypot(mm(t.GetPosition().x) - x, mm(t.GetPosition().y) - y) < 0.02]
assert len(v) == 1, v; v = v[0]; net, w, d = v.GetNet(), v.GetWidth(pcbnew.F_Cu), v.GetDrillValue()
b.Remove(v); print('removed via', v.GetNetname(), x, y)
if len(sys.argv) > 3:
    nx, ny = map(float, sys.argv[3].split(','))
    n = pcbnew.PCB_VIA(b); n.SetPosition(pcbnew.VECTOR2I_MM(nx, ny)); n.SetWidth(w); n.SetDrill(d); n.SetNet(net)
    n.SetViaType(pcbnew.VIATYPE_THROUGH); n.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); b.Add(n); print('added via', nx, ny, mm(w), mm(d))
    if len(sys.argv) > 4:
        sw, layer = float(sys.argv[4]), b.GetLayerID(sys.argv[5]); fx, fy = map(float, sys.argv[6].split(','))
        t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I_MM(fx, fy)); t.SetEnd(pcbnew.VECTOR2I_MM(nx, ny))
        t.SetWidth(pcbnew.FromMM(sw)); t.SetLayer(layer); t.SetNet(net); b.Add(t); print('added stub', sys.argv[5], sw, (fx, fy), '->', (nx, ny))
b.Save(sys.argv[1])
