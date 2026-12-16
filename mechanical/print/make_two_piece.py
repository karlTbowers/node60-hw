"""Print files for two-piece cases 1 (sliding cover) and 5 (wedge with O-ring), full size in PLA on the H2D (user, 2026-12-16:
"make print files for both"), to try how each goes together over a real 1.78 mm cord. Run with freecadcmd, then projects.py:

    freecadcmd mechanical/print/make_two_piece.py
    python3 mechanical/print/projects.py

Writes to mechanical/print/two-piece/ (committed):

    case<N>-tub.stl      standing on the front wall's outer face
    case<N>-cover.stl    standing on the north wall's outer face
    case1-strips.stl     two strips 0.8 mm thick that hold case 1's cover up over the cord while it slides

Both pieces stand up so that the faces the O-ring seals on print as upright walls, smooth, instead of as the steps of
0.2 mm layers on a slope (case 5) or on top of supports (both covers). The bodies are the Fusion exports as they are
(two-piece/step/), holes at tap-drill size, but for one change: the connectors' flange-screw holes are Ø5.2 in the tubs and Ø6.2
in the covers, not 3.94 and 4.06, because the printed connectors' seal has a lip round each that a real wall squashes and a
printed one would catch on (case 1's cover comes past it 0.8 mm high). 
Case 5's cover also has PLAY taken off the faces that lie on the tub's slopes. Slope and north wall stop that cover
at the same moment, and the slope has leverage: 0.1 mm too high and the cover stands 0.6 mm off the north face. A print is
no better than that, so here the north wall closes first and the top screws pull the cover down the last PLAY.

The board is the one already made for the three-piece fit model
(stl/board.stl): the walls it goes through are the same, which this script checks, with every step of the assembly.
Also writes, to build/print/, each cover's support blocker for projects.py: the space where the tub's walls and north
end stand, so no support lands on a sealing face."""
import os
import sys
from pathlib import Path

import FreeCAD as App
import MeshPart
import Part

MECH = Path(__file__).resolve().parents[1]
os.environ["NODE60_REF_LIB"] = os.environ["NODE60_LIQ_LIB"] = os.environ["NODE60_WO_LIB"] = "1"
sys.path.insert(0, str(MECH / "two-piece"))
import reference as r  # noqa: E402
import variants  # noqa: E402
import wedge_oring as wo  # noqa: E402

V, box, s = App.Vector, r.box, r.s
X, W, R, YN, YF, FZ = r.X, r.W, r.R, r.YN, r.YF, r.FZ
OUT, TMP, STEP = MECH / "print" / "two-piece", MECH / "build" / "print", MECH / "two-piece" / "step"
S = r.j.S
PLAY = 0.3
CASES = {1: ("", "cover", r.side_section(YN)), 5: ("wedge-oring-", "wedge_oring", wo.section(YF))}


def stand(shape, deg, like=None):
    """Turned about x to stand on one end, centred on x and y and on z 0 (by `like`'s box, to keep two shapes together)."""
    a, b = shape.copy(), (like or shape).copy()
    for q in (a, b):
        q.rotate(V(0, 0, 0), V(1, 0, 0), deg)
    c = b.BoundBox
    a.translate(V(-c.Center.x, -c.Center.y, -c.ZMin))
    return a


def write(shape, path):
    m = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.05, AngularDeflection=0.3, Relative=False)
    m.write(str(path))
    b = shape.BoundBox
    print(f"PRINT {path.name}: {b.XLength:.1f} x {b.YLength:.1f} x {b.ZLength:.1f} mm, {m.CountFacets} facets", flush=True)


OUT.mkdir(parents=True, exist_ok=True)
TMP.mkdir(parents=True, exist_ok=True)
board = Part.read(str(TMP / "board.step"))                        # make_print.py's printed board
travel, back, bad = S["insert"]["main_travel"], S["parts"]["ATM13"]["shroud"] + S["insert"]["clear"], []
for n, (pre, case, section) in CASES.items():
    tub, cover = (Part.read(str(STEP / f"{pre}{b}.step")).Solids[0] for b in ("tub", "cover"))
    p = variants.params(case)
    play = PLAY if n == 5 else 0.0
    if play:
        up = s.yz(-R - 1, X + R + 1, section).translated(V(0, 0, play))
        for zone in (box(-R - 1, W, W - 1, YN, FZ, 60), box(X - W, X + R + 1, W - 1, YN, FZ, 60), box(-R - 1, X + R + 1, wo.YS + 0.1, W + r.CR, FZ, 60)):
            cover = cover.cut(up.common(zone))
        cover = r.one(cover)
        assert len(cover.Solids) == 1 and cover.isValid()
    for c in r.j.FRONT + r.j.BACK:
        front = c in r.j.FRONT
        key, d, y = ("at13", 5.2, W + 1 - 30) if front else ("atm13", 6.2, YN - 1)
        for sg in (-1, 1):
            k = r.cyl(d, 30, (c["x"] + sg * p[f"{key}_holes"] / 2, y, p[f"{key}_z"]), (0, 1, 0))
            tub, cover = (tub.cut(k), cover) if front else (tub, cover.cut(k))
    write(stand(tub, 90), OUT / f"case{n}-tub.stl")
    write(stand(cover, -90), OUT / f"case{n}-cover.stl")
    walls = s.yz(-R - 0.5, X + R + 0.5, section).cut(box(W - 0.1, X - W + 0.1, W - 0.1, YN - 14, W, 60))
    keep = walls.cut(box(W - 0.1, X - W + 0.1, W, YN + 1, 6.2, 60))      # the side walls, the front, the north end's foot
    write(stand(keep, -90, cover), TMP / f"case{n}-cover-blocker.stl")
    ride = p.get("ride", 0.0)
    for what, piece, path in (("tub, board sliding in", tub, [V(0, -travel * k / 10, 0) for k in range(11)]),
                              ("cover, on its way", cover, [V(0, back * k / 12, ride) for k in range(13)] + [V(0, 0, 0), V(0, 0, -play)])):
        v = max(piece.translated(d).common(board).Volume for d in path)
        print(f"PRINT case {n}: {what}: {v:.3f} mm3 with the printed board, {piece.distToShape(board)[0]:.2f} mm at home", flush=True)
        bad += [what] if v > 0.05 else []
    v = cover.translated(V(0, 0, -play)).common(tub).Volume
    print(f"PRINT case {n}: cover pulled down {play} mm onto the tub: {v:.3f} mm3 shared", flush=True)
    bad += ["cover on tub"] if v > 0.05 else []
t = variants.params("cover")["ride"]                              # on the side walls' level tops, outside the cord, with a
strips = [box(x - 2.5, x + 14.5, y, y + 52, 0, t) for x, y in ((0, 0), (22, 0))]        # 12 mm edge to pull them out by
write(Part.makeCompound(strips), OUT / "case1-strips.stl")
print("print two-piece:", "ok" if not bad else "OVERLAPS " + ", ".join(bad))
