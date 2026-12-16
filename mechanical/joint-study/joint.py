"""Joint study (2026-12-09): how the lid and the north panel screw to the tub. Three versions.

    rim    a screw rim outside the 3 mm walls, at the top edge and round the north opening
    thick  the same rim carried down to the floor: walls 3 + R thick, relieved to 3 mm in a
           pocket round each connector
    step   rim, plus a lip under the lid that drops inside the walls and locates it
    thick-lip  thick walls with the same lip
    flat   thick-lip with a flat bottom: no rib, the whole floor 8 mm thick instead; and, since the plug
           models showed they are not needed (user, 2026-12-09: "remove the pockets"), no pockets, and the front and north walls as thick as their connectors are long ("make them flush")

Run with FreeCAD's command line, from anywhere:

    /Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd mechanical/joint-study/joint.py

It writes mechanical/build/joint/<version>.FCStd (three plain solids: Tub, Lid, NorthPanel; not
parametric, a study to look at and compare) and a STEP file per piece. It never opens
node60-enclosure.FCStd. Frame: version 15's (origin at the front-left-bottom outer corner of the
3 mm walls, x east, y north, z up); the new material lies outside it, at negative x, y and z.

Every number not taken from scripts/enclosure_geometry.py is Claude's choice for the study:
R, D, the screw places, the groove, the lip, the pockets.
"""
import json
import math
import os
import sys
from pathlib import Path

import FreeCAD as App
import Part

HERE = Path(__file__).resolve().parent if "__file__" in globals() else Path("mechanical/joint-study").resolve()
ROOT = HERE.parent.parent
OUT = ROOT / "mechanical" / "build" / "joint"
sys.path.insert(0, str(ROOT / "scripts"))
import enclosure_geometry as geo  # noqa: E402

V = App.Vector
S = geo.spec(geo.CURRENT)
X, Y, LOW = S["outside"]["x"], S["outside"]["y"], S["outside"]["z"]
W, LT = S["wall"], S["lid_thickness"]
RAISED = {r["label"]: r for r in S["raised"]}
BAND, HOOD = RAISED["raised front"], RAISED["T1S hood"]
SEAT, SEAT_HI = LOW - LT, BAND["z"] - LT          # wall tops: under the low lid, under the band and hood
HX0, HX1, HY0 = HOOD["x0"], HOOD["x1"], HOOD["y0"]
YN = Y - W                                        # the tub ends here; the north panel is y YN to Y

sys.path.insert(0, str(ROOT / "mechanical"))
import params as _params  # noqa: E402

J = _params.params(geo.CURRENT)   # the joint's numbers live in mechanical/params.py (JOINT)
R, D = J["rim"], J["thread"]
TAP, CLEAR = J["tap_d"], J["clear_d"]
GROOVE_W, GROOVE_D = J["groove_w"], J["groove_d"]
LIP_T, LIP_H = J["lip_t"], J["lip_h"]
LIP_G = J["lip_gap"]                               # lip to the cavity's walls (2026-12-15)
RISER = J["riser_t"]                               # the band's and the hood's upright walls
BY = BAND["y1"] - RISER                            # the band's riser is y BY to the band's north face
POCKET = 1.0     # the study's relief round each wall connector = its seal area + this; not in "flat" since 2026-12-09


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def cyl(d, h, at, axis):
    return Part.makeCylinder(d / 2, h, V(*at), V(*axis))


TAP_MODEL = 3.332     # the model's M4 tapped holes: Fusion draws M4x0.7 6H at its mean minor diameter, not tap_d
M3_MODEL = 2.529      # and M3x0.5 6H (the standoffs' threads, 2026-12-13)


def tap(h, at, axis, d=TAP_MODEL):
    """A blind tapped hole as the model has it (2026-12-13, Fusion hole features): d across (M4 by default), h from
    `at` (the shoulder) out along `axis` to the face, and the drill's 118 degree point beyond the shoulder."""
    r = d / 2
    point = Part.makeCone(r, 0, r / math.tan(math.radians(59)), V(*at), V(*axis) * -1)
    return cyl(d, h, at, axis).fuse(point)


def fuse(parts):
    s = parts[0]
    for p in parts[1:]:
        s = s.fuse(p)
    return s.removeSplitter()


def rbox(x0, x1, y0, y1, z0, z1, r_lo, r_hi):
    """A box whose four edges along y are rounded: r_lo on the two at z0, r_hi on the two at z1."""
    s = box(x0, x1, y0, y1, z0, z1)
    for z, r in ((z0, r_lo), (z1, r_hi)):
        edges = [e for e in s.Edges if len(e.Vertexes) == 2 and abs(e.Vertexes[0].Point.z - z) < 1e-6
                 and abs(e.Vertexes[1].Point.z - z) < 1e-6 and abs(e.Vertexes[0].Point.x - e.Vertexes[1].Point.x) < 1e-6]
        assert len(edges) == 2
        s = s.makeFillet(r, edges)
    return s


def keyed(c, y0, y1, rounded=False):
    """A connector's panel cutout and its two flange-screw holes, as solids from y0 to y1.
    rounded: with inside corner radii a cutter can make through a thick wall. The slot's corners as Amphenol's
    drawing has them (AT13: 4 x R4.32; ATM13: R4.00 by the board), every other inside corner cutout_small_r
    where the drawings give R0.76 and R0.80; the key starts 1 mm inside the slot so the two join."""
    t = S["cutout_types"][c["type"]]
    hw, ht, z, x = t["width"] / 2, t["tab"] / 2, c["z"], c["x"]
    a, b, top = z - t["near"], z - t["near"] + t["full"], z - t["near"] + t["total"]   # near edge down
    if rounded:
        small = J["cutout_small_r"]
        out = [rbox(x - hw, x + hw, y0, y1, a, b, t["corner"], t["corner"] if c["type"] == "AT13" else small),
               rbox(x - ht, x + ht, y0, y1, b - 1, top, small, small)]
    else:
        out = [box(x - hw, x + hw, y0, y1, a, b), box(x - ht, x + ht, y0, y1, b, top)]
    for sx in (-1, 1):
        out.append(cyl(t["hole_d"], y1 - y0, (x + sx * t["holes"] / 2, y0, z), (0, 1, 0)))
    return out


def pocket(c, y0, y1):
    t = S["cutout_types"][c["type"]]
    hu, hv = t["seal"][0] / 2 + POCKET, t["seal"][1] / 2 + POCKET
    return box(c["x"] - hu, c["x"] + hu, y0, y1, c["z"] - hv, c["z"] + hv)


FRONT = [c for c in S["cutouts"] if c["face"] == "front"]
BACK = [c for c in S["cutouts"] if c["face"] == "back"]
TOP = [c for c in S["cutouts"] if c["face"] == "top"]

# Lid screws (x, y, seat height), on the rim's centre line R/2 outside the walls.
mids = [(FRONT[i]["x"] + FRONT[i + 1]["x"]) / 2 for i in range(len(FRONT) - 1)]
LID_SCREWS = ([(x, -R / 2, SEAT_HI) for x in [-R / 2, *mids, X + R / 2]]
              + [(x, y, z) for x in (-R / 2, X + R / 2) for y, z in ((J["lid_screw_y1"], SEAT_HI), (J["lid_screw_y2"], SEAT), (J["lid_screw_y3"], SEAT))]
              + [(x, Y + R / 2, SEAT) for x in (-R / 2, X + R / 2,                       # the north corners (2026-12-12)
                                                J["lid_screw_north_x1"], X - J["lid_screw_north_x1"],
                                                J["lid_screw_north_x2"], X - J["lid_screw_north_x2"])]
              + [((HX0 + HX1) / 2 + d * J["lid_screw_hood_dx"], Y + R / 2, SEAT_HI) for d in (-1, 0, 1)])
# North panel screws (x, z), horizontal, into the wall ends and the rib under the floor's north edge.
PANEL_SCREWS = ([(x, z) for x in (-R / 2, X + R / 2) for z in (J["panel_screw_z1"], J["panel_screw_z2"])]
                + [(x, -R / 2) for x in (J["panel_screw_x1"], J["panel_screw_x2"], X / 2, X - J["panel_screw_x2"], X - J["panel_screw_x1"])])


# Version "flat" (user, 2026-12-09: "instead of a sill just make the bottom thicker"): no rib under the
# floor; the whole floor is FLOOR thick, grown downward, so the panel's lower M4 screws go into its edge.
YF = W - J["front_wall_t"]                         # "flat": the front wall's outer face, flush with the output connectors
YNO = YN + J["north_wall_t"]                       # "flat": the north panel's outer face, flush with the T1S connectors
FLOOR = J["floor_t"]                                        # = R: an M4 on its centre line, 2 mm of metal above and below
FZ = W - FLOOR                                     # the flat bottom, below version 15's z 0
FLAT_SCREWS = [(x, (W + FZ) / 2) for x, z in PANEL_SCREWS if z < 0]


def tub(version, flat=False, yn=YN):
    """yn: where the tub ends, its north face (YN until 2026-12-14; seal.py passes the joint further south)."""
    ys = YF if flat else -R                                            # outside of the front wall
    parts = [box(0, X, 0, yn, 0, W),                                   # floor
             box(0, X, 0, W, 0, SEAT_HI)]                              # front wall
    for x0, x1 in ((0, W), (X - W, X)):
        parts += [box(x0, x1, 0, yn, 0, SEAT), box(x0, x1, 0, BY, 0, SEAT_HI)]
    full = version == "thick"
    for x0, x1 in ((-R, 0), (X, X + R)):                               # outside the side walls
        parts += [box(x0, x1, ys, BY, 0 if full else SEAT_HI - D, SEAT_HI),
                  box(x0, x1, BY, yn, 0 if full else SEAT - D, SEAT),
                  box(x0, x1, yn - D, yn, FZ if flat else -R, SEAT)]                   # north opening: wall-end column
    parts.append(box(-R, X + R, ys, 0, 0 if full else SEAT_HI - D, SEAT_HI))     # outside the front wall
    if flat:
        parts.append(box(-R, X + R, ys, yn, FZ, 0))                    # the floor, thicker downward
    else:
        parts.append(box(-R, X + R, yn - D, yn, -R, 0))                # north opening: rib under the floor
    s = fuse(parts)
    for c in FRONT:
        if full and not flat:
            s = s.cut(pocket(c, -R, 0))
        for k in keyed(c, ys, W, flat):
            s = s.cut(k)
    for x, y, z in LID_SCREWS:
        if y < Y:
            s = s.cut(tap(D, (x, y, z - D), (0, 0, 1)))
    for x, z in PANEL_SCREWS:
        if z > 0 or not flat:
            s = s.cut(tap(D, (x, yn - D, z), (0, 1, 0)))
    for x, z in FLAT_SCREWS if flat else []:
        s = s.cut(tap(D, (x, yn - D, z), (0, 1, 0)))
    return s.removeSplitter()


def panel(version, flat=False, yj=YN):
    """yj: where the panel starts, the joint (YN until 2026-12-14); south of YN it holds a strip of floor and walls
    round the cavity's north end."""
    full = version == "thick"
    y1 = YNO if flat else Y + R if full else Y
    parts = [box(-R, X + R, yj, y1, FZ if flat else -R, SEAT), box(HX0 + RISER, HX1 - RISER, YN, y1, SEAT, SEAT_HI)]
    if not full:                                                       # rim along its top edge, for the lid screws
        parts += [box(-R, HX0 + RISER, Y, Y + R, SEAT - D, SEAT), box(HX1 - RISER, X + R, Y, Y + R, SEAT - D, SEAT),
                  box(HX0 + RISER, HX1 - RISER, Y, Y + R, SEAT_HI - D, SEAT_HI)]
    s = fuse(parts)
    if yj < YN:                                                        # the cavity's north end
        s = s.cut(box(W, X - W, yj - 1, YN, W, SEAT + 1))
    for c in BACK:
        if full and not flat:
            s = s.cut(pocket(c, Y, Y + R))
        for k in keyed(c, YN, max(y1, Y + R), flat):
            s = s.cut(k)
    for x, y, z in LID_SCREWS:
        if y > Y:
            s = s.cut(tap(D, (x, y, z - D), (0, 0, 1)))
    for x, z in PANEL_SCREWS:
        if z > 0 or not flat:
            s = s.cut(cyl(CLEAR, y1 - yj, (x, yj, z), (0, 1, 0)))
    for x, z in FLAT_SCREWS if flat else []:
        s = s.cut(cyl(CLEAR, y1 - yj, (x, yj, z), (0, 1, 0)))
    return s.removeSplitter()


def pad(c):
    """The screw pad under the low plate at receptacle c: a square over its screw square, corners rounded to the old
    bosses' radius, as deep as they were."""
    h = S["cutout_types"][c["type"]]["screw_square"] / 2 + geo.BOSS_D / 2
    z1 = SEAT
    b = box(c["x"] - h, c["x"] + h, c["y"] - h, c["y"] + h, z1 - geo.BOSS_H, z1)
    return b.makeFillet(geo.BOSS_D / 2, [e for e in b.Edges if abs(e.Vertexes[0].Point.z - e.Vertexes[1].Point.z) > 1e-6])


def lid(version, flush=False, groove=True):
    x0, x1, y0, y1 = -R, X + R, YF if flush else -R, YNO if flush else Y + R
    s = fuse([box(x0, x1, y0, y1, SEAT, LOW),
              box(x0, x1, y0, BAND["y1"], SEAT, BAND["z"]),
              box(HX0, HX1, HY0, y1, SEAT, HOOD["z"])])
    s = s.cut(box(x0, x1, y0, BY, SEAT, SEAT_HI))                       # under the band
    s = s.cut(box(HX0 + RISER, HX1 - RISER, HY0 + RISER, y1, SEAT, SEAT_HI))        # under the hood
    bosses = [pad(c) for c in TOP]       # one screw pad per receptacle (2026-12-13; four Ø8 columns until then)
    add = bosses
    if version == "step":
        z = SEAT - LIP_H
        g = LIP_G
        add = bosses + [box(W + g, W + g + LIP_T, BY + W + W, YN - g - LIP_T, z, SEAT),          # inside the west wall
                        box(X - W - g - LIP_T, X - W - g, BY + W + W, YN - g - LIP_T, z, SEAT),  # inside the east wall
                        box(W + g, HX0 - 1, YN - g - LIP_T, YN - g, z, SEAT),                    # inside the north panel
                        box(HX1 + 1, X - W - g, YN - g - LIP_T, YN - g, z, SEAT)]
    s = fuse([s] + add)
    for c in TOP:
        s = s.cut(cyl(S["cutout_types"][c["type"]]["d"], 60, (c["x"], c["y"], 0), (0, 0, 1)))
        h = S["cutout_types"][c["type"]]["screw_square"] / 2      # the receptacle's screws: blind tapped holes
        for dx in (-h, h):
            for dy in (-h, h):
                s = s.cut(tap(J["rec_hole"], (c["x"] + dx, c["y"] + dy, LOW - J["rec_hole"]), (0, 0, 1)))
    # Gasket groove over the middle of the wall, on each level run of the joint (the four steps
    # between the levels are not designed: the groove just stops at them).
    g0, g1 = (W - GROOVE_W) / 2, (W + GROOVE_W) / 2
    ring = box(g0, X - g0, g0, Y - g0, 0, 100).cut(box(g1, X - g1, g1, Y - g1, 0, 100))
    low = box(x0, x1, BAND["y1"], y1, SEAT, SEAT + GROOVE_D).cut(box(HX0, HX1, HY0, y1, 0, 100))
    high = fuse([box(x0, x1, y0, BY, SEAT_HI, SEAT_HI + GROOVE_D),
                 box(HX0 + RISER, HX1 - RISER, HY0 + RISER, y1, SEAT_HI, SEAT_HI + GROOVE_D)])
    if groove:                                     # the study's lid groove; seal.slope() has the gasket's own
        s = s.cut(ring.common(low)).cut(ring.common(high))
    for x, y, z in LID_SCREWS:
        s = s.cut(cyl(CLEAR, LT, (x, y, z), (0, 0, 1)))
    return s.removeSplitter()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    table = {}
    for version in ("rim", "thick", "step", "thick-lip", "flat"):
        doc = App.newDocument("joint_" + version.replace("-", "_"))
        doc.UseHasher = False
        flat = version == "flat"
        walls = "thick" if flat or version.startswith("thick") else "rim"
        shapes = {"Tub": tub(walls, flat), "NorthPanel": panel(walls, flat),
                  "Lid": lid("step" if version in ("step", "thick-lip", "flat") else version, flat)}
        row = {}
        for name, sh in shapes.items():
            assert sh.isValid() and len(sh.Solids) == 1, (version, name, sh.isValid(), len(sh.Solids))
            doc.addObject("Part::Feature", name).Shape = sh
            sh.exportStep(str(OUT / f"{version}-{name.lower()}.step"))
            bb = sh.BoundBox
            row[name] = {"volume_cm3": round(sh.Volume / 1000, 1),
                         "box": [round(v, 2) for v in (bb.XLength, bb.YLength, bb.ZLength)]}
        all3 = Part.makeCompound(list(shapes.values()))
        all3.exportStep(str(OUT / f"{version}-assembled.step"))
        ex = [shapes["Tub"], shapes["NorthPanel"].translated(V(0, 45, 0)), shapes["Lid"].translated(V(0, 0, 55))]
        Part.makeCompound(ex).exportStep(str(OUT / f"{version}-exploded.step"))
        bb = all3.BoundBox
        row["outside"] = [round(v, 2) for v in (bb.XLength, bb.YLength, bb.ZLength)]
        row["z"] = [round(bb.ZMin, 2), round(bb.ZMax, 2)]
        row["lid_screws"] = len(LID_SCREWS)
        row["panel_screws"] = len(PANEL_SCREWS)
        row["overlap_mm3"] = {f"{a}/{b}": round(shapes[a].common(shapes[b]).Volume, 3)
                              for a, b in (("Tub", "Lid"), ("Tub", "NorthPanel"), ("Lid", "NorthPanel"))}
        table[version] = row
        doc.recompute()
        doc.saveAs(str(OUT / f"{version}.FCStd"))
        print(version, json.dumps(row))
    (OUT / "table.json").write_text(json.dumps(table, indent=1) + "\n")


if os.environ.get("NODE60_JOINT_LIB") != "1":      # freecad/model.py imports this file for its reference solids
    main()
