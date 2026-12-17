"""Print files for a full-size fit model on the user's Bambu Lab H2D (user, 2026-12-15: black PLA case, green PLA
board with its connectors; "Top side only", screws self-tapping into the PLA, straight to full size, no printer MCP).

Run with freecadcmd after build.py (the case's STEP from Fusion) and board_step.py (the board's STEP):

    freecadcmd mechanical/print/make_print.py

Writes the STL files to mechanical/print/stl/ (committed: run again and commit after the model or the board changes):

    tub.stl          black  floor down, as installed
    northpanel.stl   black  on its outer (north) face: the T1S cutouts stand vertical and need no support
    lid.stl          black  right side up: tree supports under the low plate (the receptacle pads and the lip
                            both reach 4 mm below it) and inside the band and the hood
    board.stl        green  the board, bottom down; top side only (see board())

and the printed board's STEP to mechanical/step/fit-model-board.step, which is committed.

The case pieces are the Fusion bodies as exported, holes at tap-drill size (M4 3.3 mm, M3 2.5 mm), for screws
driven straight into the PLA. Every piece keeps the enclosure frame in x and y, moved to stand on z 0.
"""
import json
import sys
from pathlib import Path

import FreeCAD as App
import MeshPart
import Part

MECH = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MECH.parent / "scripts"))
import enclosure_geometry as geo  # noqa: E402

OUT = MECH / "build" / "print"          # board.step for print_fit.py (not committed)
STL = MECH / "print" / "stl"            # the STL files, committed (user, 2026-12-15)
P = json.loads((MECH / "build" / "params.json").read_text())["params"]
SEAL_TRIM = 0.3        # each connector's seal stops this far short of its wall (the model's seals reach 1 mm in)


def mesh(shape, name, rot=None):
    s = shape.copy()
    if rot:
        s.rotate(App.Vector(0, 0, 0), App.Vector(*rot[0]), rot[1])
    b = s.BoundBox
    s.translate(App.Vector(0, 0, -b.ZMin))
    m = MeshPart.meshFromShape(Shape=s, LinearDeflection=0.05, AngularDeflection=0.3, Relative=False)   # far under
    assert m.isSolid() and not m.hasNonManifolds(), f"{name}: the mesh is not closed (Bambu Studio: non-manifold edges)"
    STL.mkdir(parents=True, exist_ok=True)                                                           # the nozzle
    m.write(str(STL / f"{name}.stl"))
    b = s.BoundBox
    print(f"PRINT {name}.stl: {b.XLength:.1f} x {b.YLength:.1f} x {b.ZLength:.1f} mm, {s.Volume / 1000:.0f} cm3 solid, "
          f"{m.CountFacets} facets")


def board():
    """The board as a 2 mm slab (outline 230 x 110 mm, corners R5, the four M3 holes Ø3.2) with its top-side parts
    from KiCad's STEP above the top face: the six AT13 and two ATM13 connectors, both busbars, C207 and the
    rest (J401 and J402 are left out of board.step: bench-only, scripts/bench_only_parts.txt), so the model checks the wall cutouts, the north panel, the lid's band, hood and bosses, the busbars under
    the lid and the mounting holes over the side blocks. Changed for printing:
    - nothing under the board (the underside's clearances are checked in CAD) and no pin tails;
    - each connector's seal, with its lips round the flange screws, cut flat SEAL_TRIM short of its wall: all but the
      shroud ends there, since a printed seal does not compress (until 2026-12-16 only the shifted case was cut away,
      which left the lips inside the screw holes and, beside them, slivers the mesh folded over: 108 bad edges);
    - each output connector's underside, 0.2 to 2 mm above the board, carried down to it, and past the board's edge (0.2 mm)
      down to the plate: no support in there, and no overhang without any (Bambu Studio warned of six);
    - the gap under each part (0.08 mm of solder under a busbar, 0.24 mm under C207) filled down to the board;
    - parts under 1 mm tall left out."""
    B = geo.spec(geo.CURRENT)["board"]
    sol = Part.read(str(MECH / "build" / "joint" / "board.step")).Solids
    pcb = max(sol, key=lambda s: s.BoundBox.XLength * s.BoundBox.YLength)
    bb = pcb.BoundBox
    sh = App.Vector(B["x0"] - bb.XMin, B["y0"] - bb.YMin, B["z0"] - bb.ZMin)
    z0, t = B["z0"], bb.ZLength
    top = z0 + t
    x0, x1, y0, y1, r = B["x0"], B["x1"], B["y0"], B["y1"], P["board_r"]
    slab = Part.makeBox(x1 - x0, y1 - y0, t, App.Vector(x0, y0, z0))
    slab = slab.makeFillet(r, [e for e in slab.Edges if abs(e.Vertexes[0].Point.x - e.Vertexes[1].Point.x) < 1e-6
                               and abs(e.Vertexes[0].Point.y - e.Vertexes[1].Point.y) < 1e-6])
    for m in ("mh901", "mh902", "mh903", "mh904"):
        slab = slab.cut(Part.makeCylinder(1.6, t + 2, App.Vector(P[f"{m}_x"], P[f"{m}_y"], z0 - 1)))
    above = Part.makeBox(400, 400, 100, App.Vector(-100, -100, top - 0.05))
    inside = {"front": P["wall"], "north": y1 + (y0 - P["wall"])}      # the walls' inside faces: y 3 and 114

    def trim(s, side):
        """The connector with everything past the trim plane gone but its shroud, whose box is measured 8 mm out."""
        b, out = s.BoundBox, -1 if side == "front" else 1
        y = inside[side] - out * SEAL_TRIM
        far = s.common(Part.makeBox(400, 0.02, 400, App.Vector(-100, inside[side] + out * 8.0, -100))).BoundBox
        past = Part.makeBox(b.XLength + 2, 40, b.ZLength + 2, App.Vector(b.XMin - 1, y - 40 if out < 0 else y, b.ZMin - 1))
        m = 0.15
        s = s.cut(past.cut(Part.makeBox(far.XLength + 2 * m, 100, far.ZLength + 2 * m, App.Vector(far.XMin - m, y - 50, far.ZMin - m))))
        s = s.cut((tub if side == "front" else panel).translated(App.Vector(0, -out * SEAL_TRIM, 0)))   # the rest of the seal
        if side == "north":
            return s                                    # the T1S pair needs no feet (and their mesh does not close with them)
        low = [f for f in s.Faces if isinstance(f.Surface, Part.Plane) and f.normalAt(0, 0).z < -0.999 and f.BoundBox.ZMax < top + 2.5]
        feet = [f.extrude(App.Vector(0, 0, z0 - f.BoundBox.ZMin)) for f in low]
        return s.multiFuse([q for f in feet for q in (f.common(above), f.cut(Part.makeBox(400, y1 - y0, 100, App.Vector(-100, y0, -50)))) if q.Volume > 1e-6])

    parts = []
    for s in sol:
        if s is pcb:
            continue
        s = s.translated(sh)
        b = s.BoundBox
        if b.ZMax < top + 1.0:
            continue
        s = s.common(above)
        if s.Volume < 1e-3:
            continue
        if b.ZLength > 20 and b.YMin < y0:              # an output connector through the front wall
            s = trim(s, "front")
        elif b.ZLength > 20 and b.YMax > y1:            # a T1S connector through the north panel
            s = trim(s, "north")
        elif b.XLength > 40 and 3.0 < b.ZLength < 3.6:  # a busbar: fill the gap under it
            s = s.fuse(Part.makeBox(b.XLength, b.YLength, b.ZMin - top + 0.1, App.Vector(b.XMin, b.YMin, top - 0.05)))
        elif s.BoundBox.ZMin > top + 1e-3:              # any other part on its solder: the same shape carried down
            s = s.fuse(s.translated(App.Vector(0, 0, top - 0.05 - s.BoundBox.ZMin)))
        parts.append(s)
    out = slab.multiFuse(parts).removeSplitter()
    assert len(out.Solids) == 1, f"the board is in {len(out.Solids)} pieces"
    print(f"board: {len(parts)} top-side parts on the slab")
    return out


tub, panel, lid = (Part.read(str(MECH / "build" / f"{n}.step")) for n in ("tub", "northpanel", "lid"))
mesh(tub, "tub")
mesh(panel, "northpanel", rot=((1, 0, 0), -90))        # outer (north) face down
mesh(lid, "lid")
OUT.mkdir(parents=True, exist_ok=True)
b = board()
b.exportStep(str(OUT / "board.step"))     # for checks/print_fit.py
(MECH / "step").mkdir(exist_ok=True)
b.exportStep(str(MECH / "step" / "fit-model-board.step"))     # committed (user, 2026-12-15)
mesh(b, "board")
