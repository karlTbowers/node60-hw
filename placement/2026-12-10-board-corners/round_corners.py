#!/usr/bin/env python3
"""round_corners.py BOARD [OUT] -- round the board outline's four corners to R mm, so the enclosure's
cavity corners can take a radius a cutter can make (they are 37.7 mm deep; a square board corner 0.85 and
0.50 mm from the walls allows R2.27 at most there). The outline stays one Edge.Cuts rectangle, with a corner
radius. Copper that the new edge cuts off is moved: only the GND ring's via at the north-west corner.
A second run changes nothing. KiCad's Python."""
import math, sys, pcbnew
mm, MM = pcbnew.ToMM, pcbnew.FromMM
R = 5.0            # board corner radius (user, 2026-12-10: "round or chamfer the board corners"; the figure is Claude's)
INSET = 1.0        # the GND ring runs this far inside the edge
b = pcbnew.LoadBoard(sys.argv[1]); out = sys.argv[2] if len(sys.argv) > 2 else sys.argv[1]
edge = [d for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]
assert len(edge) == 1 and edge[0].GetShape() == pcbnew.SHAPE_T_RECT, "the outline is no longer one rectangle"
o = edge[0]
x0, x1 = sorted((mm(o.GetStart().x), mm(o.GetEnd().x))); y0, y1 = sorted((mm(o.GetStart().y), mm(o.GetEnd().y)))
print(f"outline ({x0:g}, {y0:g}) to ({x1:g}, {y1:g}); corner radius {mm(o.GetCornerRadius()):g} -> {R:g} mm")
o.SetCornerRadius(MM(R))
edge_cl = mm(b.GetDesignSettings().m_CopperEdgeClearance)
for cx, cy, sx, sy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
    ax, ay = cx + sx * R, cy + sy * R                      # the corner arc's centre
    for t in list(b.GetTracks()):
        pts = [t.GetPosition()] if t.GetClass() == "PCB_VIA" else [t.GetStart(), t.GetEnd()]
        half = mm(t.GetWidth(pcbnew.F_Cu) if t.GetClass() == "PCB_VIA" else t.GetWidth()) / 2
        for p in pts:
            dx, dy = (ax - mm(p.x)) * sx, (ay - mm(p.y)) * sy
            if dx <= 0 or dy <= 0:
                continue
            room = R - math.hypot(dx, dy) - half           # copper's edge to the new board edge
            if room < edge_cl:
                assert t.GetClass() == "PCB_VIA" and t.GetNetname() == "GND", f"not a GND via in the corner: {t.GetClass()} {t.GetNetname()}"
                k = (R - INSET) / math.sqrt(2)             # on the corner's diagonal, INSET inside the arc
                nx, ny = ax - sx * k, ay - sy * k
                print(f"GND via ({mm(p.x):.3f}, {mm(p.y):.3f}) had {room:.2f} mm to the new edge: moved to ({nx:.3f}, {ny:.3f})")
                t.SetPosition(pcbnew.VECTOR2I(MM(nx), MM(ny)))
b.Save(out)
