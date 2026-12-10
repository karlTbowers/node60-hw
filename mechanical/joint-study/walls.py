"""Do the thick walls need a pocket round each connector? (user's question, 2026-12-09)

The front wall and the north panel at their full 11 mm, with only each connector's panel cutout
and flange-screw holes through them, and the connectors from the board's STEP export in place.

    freecadcmd mechanical/joint-study/walls.py     # needs build/joint/board.step (see check_fit.py)

Writes build/joint/walls-*.step and prints what stands out of each wall.
"""
import os
import sys
from pathlib import Path

import FreeCAD as App
import Part

HERE = Path(__file__).resolve().parent if "__file__" in globals() else Path("mechanical/joint-study").resolve()
os.environ["NODE60_JOINT_LIB"] = "1"
sys.path.insert(0, str(HERE))
import joint as j  # noqa: E402

V = App.Vector
X, Y, W, R = j.X, j.Y, j.W, j.R
B = j.S["board"]


def wall(cutouts, y0, y1, tall):
    s = j.box(-R, X + R, y0, y1, j.FZ, j.SEAT_HI if tall is None else j.SEAT)
    if tall:
        s = s.fuse(j.box(tall[0], tall[1], y0, y1, j.SEAT, j.SEAT_HI))
    for c in cutouts:
        for k in j.keyed(c, y0, y1):
            s = s.cut(k)
    return s.removeSplitter()


board = Part.read(str(j.OUT / "board.step"))
pcb = max(board.Solids, key=lambda s: s.BoundBox.XLength * s.BoundBox.YLength).BoundBox
shift = V(B["x0"] - pcb.XMin, B["y0"] - pcb.YMin, B["z0"] - pcb.ZMin)
solids = [s.translated(shift) for s in board.Solids]
front = wall(j.FRONT, -R, W, None)
north = wall(j.BACK, j.YN, Y + R, (j.HX0 + W, j.HX1 - W))
for name, w, cuts, outer, sign in (("front wall, output connectors (AT13)", front, j.FRONT, -R, -1),
                                   ("north wall, T1S connectors (ATM13)", north, j.BACK, Y + R, 1)):
    conns = [s for s in solids if any(abs(s.BoundBox.Center.x - c["x"]) < 2 for c in cuts)
             and s.BoundBox.ZLength > 20 and (s.BoundBox.YMin < 0 if sign < 0 else s.BoundBox.YMax > Y)]
    assert len(conns) == len(cuts), (name, len(conns))
    tip = min(s.BoundBox.YMin for s in conns) if sign < 0 else max(s.BoundBox.YMax for s in conns)
    inner = W if sign < 0 else j.YN
    hit = max(w.common(s).Volume for s in conns)
    # the shroud's own section where it leaves the wall, and the cutout round it
    c0, s0 = cuts[0], next(s for s in conns if abs(s.BoundBox.Center.x - cuts[0]["x"]) < 2)
    slab = s0.common(j.box(c0["x"] - 30, c0["x"] + 30, min(outer, outer - sign * 0.2), max(outer, outer - sign * 0.2), 0, 60))
    sb = slab.BoundBox
    t = j.S["cutout_types"][c0["type"]]
    print(f"{name}:")
    print(f"  wall {abs(outer - inner):.1f} mm thick; the shroud ends {abs(tip - inner):.2f} mm from the inside face, "
          f"so {abs(tip - outer):.2f} mm stands out of the wall")
    print(f"  shroud where it leaves the wall: {sb.XLength:.2f} wide x {sb.ZLength:.2f} high; cutout {t['width']:.2f} wide x {t['total']:.2f} high")
    print(f"  wall against connector model, shared volume: {hit:.2f} mm3 (the flange seal, uncompressed in the model, is inside the wall's face)")
    Part.makeCompound([w] + conns).exportStep(str(j.OUT / ("walls-front.step" if sign < 0 else "walls-north.step")))
Part.makeCompound([front, north] + [s for s in solids]).exportStep(str(j.OUT / "walls-both-with-board.step"))
print("WALLS done")
