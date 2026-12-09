#!/usr/bin/env python3
"""U501's exposed pad: the middle row of three GND vias, so the pad has Microchip's 3 x 3 again (land pattern
C04-2500 Rev B, DS60001573K p. 267: nine vias, 0.33 mm holes, 1.20 mm pitch).

    KPY add_row.py BOARD OUT

Each new via is a copy of an existing pad via (size, hole, tenting and filling as they are), at the x of the two
rows that are there and at the y halfway between them. Stops if the pad does not hold exactly two rows of three.
"""
import sys
import pcbnew
F, T = pcbnew.FromMM, pcbnew.ToMM
b = pcbnew.LoadBoard(sys.argv[1])
u = next(f for f in b.GetFootprints() if f.GetReference() == "U501")
pad = max(u.Pads(), key=lambda p: p.GetSize().x * p.GetSize().y)
box = pad.GetBoundingBox()
vias = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and t.GetNetCode() == pad.GetNetCode() and box.Contains(t.GetPosition())]
ys = sorted({round(T(v.GetPosition().y), 3) for v in vias}); xs = sorted({round(T(v.GetPosition().x), 3) for v in vias})
if len(vias) != 6 or len(ys) != 2 or len(xs) != 3:
    sys.exit(f"U501 pad {pad.GetNumber()}: {len(vias)} vias in rows {ys}, columns {xs}; expected two rows of three")
y = round((ys[0] + ys[1]) / 2, 3)
for x in xs:
    v = vias[0].Duplicate(); v.SetPosition(pcbnew.VECTOR2I(F(x), F(y))); b.Add(v)
    print(f"GND via {T(v.GetWidth(pcbnew.F_Cu))}/{T(v.GetDrill())} at ({x}, {y})")
print(f"rows now at y {ys[0]}, {y}, {ys[1]} (pitch {y - ys[0]:.3f} mm), columns at x {xs} (pitch {xs[1] - xs[0]:.3f} mm)")
b.Save(sys.argv[2])
