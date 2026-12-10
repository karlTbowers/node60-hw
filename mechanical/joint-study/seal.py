"""Seal study (2026-12-09): the lid's seal line has four vertical steps that no screw squeezes
(user: "it does not look like there would be a good seal around the T1S section of the north wall
and the top lid"). Two ways out, both built on the chosen joint (joint.py's "flat"):

    slope       each step becomes a slope, on the wall and under the lid, so one gasket runs through:
                the two side walls north of the band, and the north panel either side of the hood
    hood-panel  the T1S hood becomes part of the north panel; the lid gets an opening round it and
                seals on a ledge at the low lid's level. The two steps at the band stay as they are.

    freecadcmd mechanical/joint-study/seal.py      # after kicad-cli's board.step exists: check_fit.py

Writes mechanical/build/joint/<version>.FCStd and STEP files like joint.py. Plain solids, a study.
Angles, the ledge and the screw places are Claude's choices.
"""
import json
import math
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
X, Y, W, R, D, LT = j.X, j.Y, j.W, j.R, j.D, j.LT
SEAT, HI, LOW, BY, YN, YNO = j.SEAT, j.SEAT_HI, j.LOW, j.BY, j.YN, j.YNO
HX0, HX1, HY0 = j.HX0, j.HX1, j.HY0
RISER = j.RISER
TOP = j.BAND["z"]
assert j.HOOD["z"] == TOP
G0, G1, GD = (W - j.GROOVE_W) / 2, (W + j.GROOVE_W) / 2, j.GROOVE_D

HIP = j.J["hip_run"]                        # the blocks' hips, 60 degrees
RUN_S, RUN_H = j.J["slope_side_run"], j.J["slope_hood_run"]     # mechanical/params.py: 45 and 50 degrees
SIDE_DEG, HOOD_DEG = (round(math.degrees(math.atan((HI - SEAT) / r)), 1) for r in (RUN_S, RUN_H))

HOOD_SOUTH = 14.4                          # hood-panel: the hood this much longer to the south, to slide over the
HY0N = HY0 - HOOD_SOUTH                    # T1S connectors (checks/two_piece.py)
LEDGE = 9.0                                # ledge round the hood, under the lid: groove, then an M4
LEDGE_Z = max(b["z1"] for b in j.S["busbars"]) + 0.55      # its underside clears the GND busbar it passes over
LEDGE_SCREW = 5.5                          # screw centre from the hood's face
LEDGE_G0, LEDGE_G1 = 0.75, 2.75            # gasket groove, from the hood's face


def prism_yz(pts, x0, x1):
    w = Part.makePolygon([V(x0, y, z) for y, z in pts + pts[:1]])
    return Part.Face(w).extrude(V(x1 - x0, 0, 0))


def prism_xz(pts, y0, y1):
    w = Part.makePolygon([V(x, y0, z) for x, z in pts + pts[:1]])
    return Part.Face(w).extrude(V(0, y1 - y0, 0))


def one(s):
    s = s.removeSplitter()
    return s.Solids[0] if len(s.Solids) == 1 else s


# ---------------------------------------------------------------- slope
def slope():
    """The chosen case. Since the user's machining review of 2026-12-09: each slope starts at the outer edge
    of the band or the hood, so its top runs on from theirs with no ledge; the lid's block over each slope is
    hipped (it also slopes away along the other axis) so no square end is left; the band's and the hood's top
    edges are chamfered."""
    tub, panel, lid = j.tub("thick", True), j.panel("thick", True), j.lid("step", True)
    A = j.BAND["y1"]                                              # side walls: the high seat ends at the band's outer face
    C = j.J["edge_chamfer"]
    sides = ((-R, W, 2 * W, 1), (X - W, X + R, X - 2 * W, -1))    # wall x range; the block's inner edge; the way inward
    for a, b, _, _ in sides:
        tub = tub.fuse(j.box(a, b, BY, A, SEAT, HI)).fuse(prism_yz([(A, SEAT), (A, HI), (A + RUN_S, SEAT)], a, b))
    hood = ((HX0, -1), (HX1, 1))                                  # hood's outer faces, the way outward
    for x, d in hood:
        panel = panel.fuse(j.box(min(x, x - d * RISER), max(x, x - d * RISER), YN, YNO, SEAT, HI))
        panel = panel.fuse(prism_xz([(x, SEAT), (x, HI), (x + d * RUN_H, SEAT)], YN, YNO))
    quad_s = [(A, SEAT), (A + RUN_S, SEAT), (A + RUN_S, LOW), (A, TOP)]
    for a, b, e, d in sides:
        x0, x1 = min(a, e + d * HIP), max(b, e + d * HIP)
        block = prism_yz(quad_s, x0, x1)
        block = block.cut(prism_xz([(e, TOP), (e + d * HIP, LOW), (e + d * HIP, TOP + 1), (e, TOP + 1)], A, A + RUN_S))
        lid = lid.fuse(block)
    ys = YN - W - HIP                                           # the hood blocks' hips start here
    for x, d in hood:
        block = prism_xz([(x, SEAT), (x + d * RUN_H, SEAT), (x + d * RUN_H, LOW), (x, TOP)], ys, YNO)
        block = block.cut(prism_yz([(ys, LOW), (ys, TOP + 1), (YN - W, TOP + 1), (YN - W, TOP)], min(x, x + d * RUN_H), max(x, x + d * RUN_H)))
        lid = lid.fuse(block)
    lid = lid.cut(tub).cut(panel)
    for a, b in ((G0, G1), (X - G1, X - G0)):                     # the groove runs on to the slope and up it
        lid = lid.cut(j.box(a, b, BY, A, HI, HI + GD))
        lid = lid.cut(prism_yz([(A, HI), (A + RUN_S, SEAT), (A + RUN_S, SEAT + GD), (A, HI + GD)], a, b))
    for x, d in hood:
        lid = lid.cut(j.box(min(x, x - d * RISER), max(x, x - d * RISER), Y - G1, Y - G0, HI, HI + GD))
        lid = lid.cut(prism_xz([(x, HI), (x + d * RUN_H, SEAT), (x + d * RUN_H, SEAT + GD), (x, HI + GD)], Y - G1, Y - G0))
    lid = lid.cut(prism_yz([(A - C, TOP), (A, TOP), (A, TOP - C)], 2 * W, X - 2 * W))            # band's north edge
    lid = lid.cut(prism_yz([(HY0, TOP - C), (HY0, TOP), (HY0 + C, TOP)], HX0, HX1))               # hood's south edge
    for x, d in hood:                                                                             # hood's side edges
        lid = lid.cut(prism_xz([(x, TOP - C), (x, TOP), (x - d * C, TOP)], HY0, YN - W))
    # Inside corner radii (user, 2026-12-09: "Yes, add radii"): the hood's inside corners here; the connector
    # cutouts' are in joint.keyed().
    tub, panel, lid = one(tub), one(panel), one(lid)
    tub = fillet(tub, [(W, W), (X - W, W)], 2, j.J["cavity_r"])              # the cavity's two front corners
    lid = fillet(lid, [(HX0 + RISER, HY0 + RISER), (HX1 - RISER, HY0 + RISER)], 2, j.J["inside_r"], zmax=HI + 0.01)
    return {"Tub": one(tub), "NorthPanel": one(panel), "Lid": one(lid)}, len(j.LID_SCREWS)


def fillet(shape, pts, axis, r, zmax=None):
    """Round the straight edges that run along `axis` (1 = y, 2 = z) through the given points."""
    other = [k for k in range(3) if k != axis]
    edges = []
    for e in shape.Edges:
        if len(e.Vertexes) != 2 or e.Curve.TypeId != "Part::GeomLine":
            continue
        p, q = e.Vertexes[0].Point, e.Vertexes[1].Point
        if any(abs(p[k] - q[k]) > 1e-6 for k in other) or abs(p[axis] - q[axis]) < 1e-6:
            continue
        if zmax is not None and max(p.z, q.z) > zmax:
            continue
        if any(abs(p[other[0]] - u) < 1e-6 and abs(p[other[1]] - v) < 1e-6 for u, v in pts):
            edges.append(e)
    assert len(edges) == len(pts), (len(edges), len(pts))
    return shape.makeFillet(r, edges)


# ---------------------------------------------------------------- hood on the panel
def ledge_screws():
    ys = (HY0N + 8, (HY0N + YN) / 2, YN - 8)
    xs = (HX0 + 15, (HX0 + HX1) / 2, HX1 - 15)
    return ([(x, y) for x in (HX0 - LEDGE_SCREW, HX1 + LEDGE_SCREW) for y in ys]
            + [(x, HY0N - LEDGE_SCREW) for x in xs])


def hood_panel():
    hood_level = [s for s in j.LID_SCREWS if s[1] > Y and s[2] == HI]
    keep = j.LID_SCREWS
    j.LID_SCREWS = [s for s in keep if s not in hood_level]
    try:
        tub, panel, lid = j.tub("thick", True), j.panel("thick", True), j.lid("step", True)
    finally:
        j.LID_SCREWS = keep
    b = j.box
    inside = b(HX0 + RISER, HX1 - RISER, HY0N + RISER, YN, 0, HI)                        # the hood's inside, kept open
    hood = [b(HX0, HX1, HY0N, YNO, HI, TOP),                               # cap
            b(HX0, HX0 + RISER, HY0N, YNO, SEAT, HI), b(HX1 - RISER, HX1, HY0N, YNO, SEAT, HI),
            b(HX0, HX1, HY0N, HY0N + RISER, SEAT, HI),                           # south riser
            b(HX0 - LEDGE, HX1 + LEDGE, HY0N - LEDGE, YN, LEDGE_Z, SEAT).cut(inside)]
    for h in hood:
        panel = panel.fuse(h)
    for x, y in ledge_screws():
        panel = panel.cut(j.cyl(j.TAP, SEAT - LEDGE_Z, (x, y, LEDGE_Z), (0, 0, 1)))
    lid = lid.cut(b(HX0, HX1, HY0N, YNO, 0, 100))                          # the opening the hood stands in
    ring = (b(HX0 - LEDGE_G1, HX1 + LEDGE_G1, HY0N - LEDGE_G1, Y - G0, SEAT, SEAT + GD)
            .cut(b(HX0 - LEDGE_G0, HX1 + LEDGE_G0, HY0N - LEDGE_G0, YNO, 0, 100)))
    lid = lid.cut(ring)
    for x, y in ledge_screws():
        lid = lid.cut(j.cyl(j.CLEAR, LT, (x, y, SEAT), (0, 0, 1)))
    lid = lid.cut(panel)                                                     # the lip stops at the ledge
    return {"Tub": one(tub), "NorthPanel": one(panel), "Lid": one(lid)}, len(keep) - len(hood_level) + len(ledge_screws())


def main():
    table = {}
    for version, make in (("slope", slope), ("hood-panel", hood_panel)):
        shapes, screws = make()
        doc = App.newDocument("seal_" + version.replace("-", "_"))
        doc.UseHasher = False
        row = {}
        for name, sh in shapes.items():
            assert sh.isValid() and sh.ShapeType == "Solid", (version, name, sh.isValid(), sh.ShapeType)
            doc.addObject("Part::Feature", name).Shape = sh
            sh.exportStep(str(j.OUT / f"{version}-{name.lower()}.step"))
            row[name] = round(sh.Volume / 1000, 1)
        all3 = Part.makeCompound(list(shapes.values()))
        all3.exportStep(str(j.OUT / f"{version}-assembled.step"))
        Part.makeCompound([shapes["Tub"], shapes["NorthPanel"].translated(V(0, 45, 0)),
                           shapes["Lid"].translated(V(0, 0, 55))]).exportStep(str(j.OUT / f"{version}-exploded.step"))
        bb = all3.BoundBox
        row["total_cm3"] = round(sum(row.values()), 1)
        row["outside"] = [round(v, 2) for v in (bb.XLength, bb.YLength, bb.ZLength)]
        row["lid_screws"] = screws
        row["overlap_mm3"] = {f"{a}/{b}": round(shapes[a].common(shapes[b]).Volume, 3)
                              for a, b in (("Tub", "Lid"), ("Tub", "NorthPanel"), ("Lid", "NorthPanel"))}
        table[version] = row
        doc.recompute()
        doc.saveAs(str(j.OUT / f"{version}.FCStd"))
        print(version, json.dumps(row))
    print("slope runs: side walls %.1f mm at %g deg, beside the hood %.1f mm at %g deg" % (RUN_S, SIDE_DEG, RUN_H, HOOD_DEG))
    (j.OUT / "table-seal.json").write_text(json.dumps(table, indent=1) + "\n")


if os.environ.get("NODE60_SEAL_LIB") != "1":      # freecad/model.py imports this file for its reference solids
    main()
