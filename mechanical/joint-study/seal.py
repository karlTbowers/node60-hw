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

HIP = j.J["hip_run"]                        # the side cones' reach away from their slopes (a 60 degree hip's run)
RUN_S, RUN_H = j.J["slope_side_run"], j.J["slope_hood_run"]     # mechanical/params.py: 45 and 60 degrees (50 beside the hood until 2026-12-11)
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
KR, KM, LKR = j.J["knee_r"], j.J["knee_m"], j.J["lid_knee_r"]                # the knees' radius; how far the knee profiles reach past them
GW, GDP, GL = j.J["groove_w"], j.J["groove_d"], j.J["groove_land"]      # the gasket groove (2026-12-12)
CR = j.J["cavity_r"]
MOUNTS = ("mh901", "mh902", "mh903", "mh904")    # the board's four M3 holes (2026-12-14)
YJ = YN - j.J["panel_inset"]                     # the tub-panel joint (2026-12-14: one flat face south of the corners)


def rounded(pts, radii):
    """A closed polygon [(u, v)] with corner k rounded to radii[k], convex or not, as edges in (u, v): lines and
    arcs. The arc of a corner meets both sides at the same distance from it and is tangent to both."""
    import FreeCAD as App  # noqa: F401
    n, out, ends = len(pts), [], []
    for k, (u, v) in enumerate(pts):
        if k not in radii:
            ends.append(((u, v), (u, v), None))
            continue
        r = radii[k]
        (pu, pv), (nu, nv) = pts[k - 1], pts[(k + 1) % n]
        a = (pu - u, pv - v)
        b = (nu - u, nv - v)
        la, lb = math.hypot(*a), math.hypot(*b)
        a, b = (a[0] / la, a[1] / la), (b[0] / lb, b[1] / lb)
        half = math.acos(max(-1.0, min(1.0, a[0] * b[0] + a[1] * b[1]))) / 2
        tl = r / math.tan(half)
        bis = (a[0] + b[0], a[1] + b[1])
        lbis = math.hypot(*bis)
        bis = (bis[0] / lbis, bis[1] / lbis)
        c = (u + bis[0] * r / math.sin(half), v + bis[1] * r / math.sin(half))
        mid = (c[0] - bis[0] * r, c[1] - bis[1] * r)
        ends.append(((u + a[0] * tl, v + a[1] * tl), (u + b[0] * tl, v + b[1] * tl), mid))
    for k in range(n):
        t1, t2, mid = ends[k]
        if mid is not None:
            out.append(("arc", t1, mid, t2))
        out.append(("line", t2, ends[(k + 1) % n][0]))
    return out


def face(edges, to3d):
    es = []
    for e in edges:
        if e[0] == "line":
            if math.dist(e[1], e[2]) > 1e-9:
                es.append(Part.LineSegment(to3d(*e[1]), to3d(*e[2])).toShape())
        else:
            es.append(Part.Arc(to3d(*e[1]), to3d(*e[2]), to3d(*e[3])).toShape())
    return Part.Face(Part.Wire(Part.__sortEdges__(es)))


def yz(x0, x1, edges):
    return face(edges, lambda u, v: V(x0, u, v)).extrude(V(x1 - x0, 0, 0))


def xz(y0, y1, edges):
    return face(edges, lambda u, v: V(u, y0, v)).extrude(V(0, y1 - y0, 0))


def knee(a, sg, run):
    """The wall top's section across a slope from (a, HI) down to (a + sg run, SEAT), knees rounded to KR,
    reaching KM past each sharp corner and 1 mm below SEAT (as fusion/model.py's knee())."""
    low = a + sg * run
    pts = [(a - sg * KM, SEAT - 1), (a - sg * KM, HI), (a, HI), (low, SEAT), (low + sg * KM, SEAT), (low + sg * KM, SEAT - 1)]
    return rounded(pts, {2: KR, 3: KR})


def groove_band(u0, u1, slopes):
    """The groove along a straight run in its own plane: the wall top's sharp section moved down by GDP across
    each surface, its corners rounded about the same centres as the wall top's (KR - GDP over a crest, KR + GDP
    in a hollow), closed 1 mm above HI. Built here from the offset lines' intersections, not from the
    tangent lengths fusion/model.py takes from mechanical/params.py."""
    pts, radii = [(u0, HI + 1)], {}
    level = HI if slopes[0][1] > 0 else SEAT
    pts.append((u0, level - GDP))
    for a, sg, run in slopes:
        theta = math.atan2(HI - SEAT, run)
        k = GDP * (1 - math.cos(theta)) / math.sin(theta)        # the offset corner's shift along the flat
        hi_c, lo_c = (a - sg * k, HI - GDP), (a + sg * run - sg * k, SEAT - GDP)
        for c, r in ((hi_c, KR - GDP), (lo_c, KR + GDP)) if sg > 0 else ((lo_c, KR + GDP), (hi_c, KR - GDP)):
            radii[len(pts)] = r
            pts.append(c)
    level = HI if slopes[-1][1] < 0 else SEAT
    pts += [(u1, level - GDP), (u1, HI + 1)]
    return rounded(pts, radii)


def rring(x0, x1, y0, y1, r, z0, z1):
    """A box with its four upright edges rounded to r."""
    b = j.box(x0, x1, y0, y1, z0, z1)
    return b.makeFillet(r, [e for e in b.Edges if abs(e.Vertexes[0].Point.z - e.Vertexes[1].Point.z) > 1e-6])


def corner_fill(x0, y0, su, sv, z0, z1):
    """What rounds a square inside corner at (x0, y0) to CR: the corner's sides run toward su, sv."""
    sq = j.box(min(x0, x0 + su * CR), max(x0, x0 + su * CR), min(y0, y0 + sv * CR), max(y0, y0 + sv * CR), z0, z1)
    return sq.cut(j.cyl(2 * CR, z1 - z0 + 2, (x0 + su * CR, y0 + sv * CR, z0 - 1), (0, 0, 1)))


def gasket_groove():
    """The groove the cord lies in, round the case in the tops of the tub and the north panel (2026-12-12):
    GL from the cavity, GW wide, GDP deep across the surface; corners in plan about the cavity's (CR + GL inside,
    CR + GL + GW outside)."""
    gi, go = W - GL, W - GL - GW
    ri, ro = CR + GL, CR + GL + GW
    yi, yo = YN + GL, YN + GL + GW
    hi_ring = rring(go, X - go, go, yo, ro, HI - GDP, HI + 1).cut(rring(gi, X - gi, gi, yi, ri, 0, 100))
    sides = [yz(go, gi, groove_band(W + CR, YN - CR, [(j.BAND["y1"], 1, RUN_S)])),
             yz(X - gi, X - go, groove_band(W + CR, YN - CR, [(j.BAND["y1"], 1, RUN_S)]))]
    north = xz(yi, yo, groove_band(W + CR, X - W - CR, [(HX0, -1, RUN_H), (HX1, 1, RUN_H)]))
    corners = []
    for cx, qx in ((W + CR, -1), (X - W - CR, 1)):
        cy = YN - CR
        ring = j.cyl(2 * ro, GDP + 1, (cx, cy, SEAT - GDP), (0, 0, 1)).cut(j.cyl(2 * ri, GDP + 3, (cx, cy, SEAT - GDP - 1), (0, 0, 1)))
        quad = j.box(min(cx, cx + qx * 20), max(cx, cx + qx * 20), cy, cy + 20, SEAT - GDP, SEAT)
        corners.append(ring.common(quad))
    g = hi_ring
    for s in sides + [north] + corners:
        g = g.fuse(s)
    return g


def slope():
    """The chosen case. Since the user's machining review of 2026-12-09: each slope starts at the outer edge
    of the band or the hood, so its top runs on from theirs with no ledge; the lid's block over each slope was
    hipped (it also sloped away along the other axis) so no square end is left, and since 2026-12-12 ends in a
    quarter cone instead (cone(); user: "Option 2 is plan of record"); the band's and the hood's top
    edges were chamfered. Since 2026-12-14 the tub ends at the joint YJ, south of the cavity's north corners,
    which are wholly in the panel. Since 2026-12-12 the knees of each slope are rounded (KR), the north panel rounds the
    cavity's north corners (CR), the gasket groove is in the tub and the panel (gasket_groove()), the lid's top
    is rounded where the raised parts meet the slopes and the low lid, which is left sharp here: the model rounds
    those edges with one Fusion fillet (lid_round_points()), which checks/against_reference.py allows for."""
    tub, panel, lid = j.tub("thick", True, yn=YJ), j.panel("thick", True, yj=YJ), j.lid("step", True, groove=False)
    A = j.BAND["y1"]                                              # side walls: the high seat ends at the band's outer face
    sides = ((-R, W, 2 * W, 1), (X - W, X + R, X - 2 * W, -1))    # wall x range; the block's inner edge; the way inward
    for a, b, _, _ in sides:
        tub = tub.cut(j.box(a, b, A - KM, YN + 1, SEAT, HI + 1)).fuse(yz(a, b, knee(A, 1, RUN_S)))
    for x, y, z in j.LID_SCREWS:                                  # the knees reach over the threads at lid_screw_y2
        if y < Y:
            tub = tub.cut(j.tap(j.D, (x, y, z - j.D), (0, 0, 1)))
    hood = ((HX0, -1), (HX1, 1))                                  # hood's outer faces, the way outward
    for x, d in hood:
        panel = panel.cut(j.box(min(x - d * KM, x + d * (RUN_H + KM)), max(x - d * KM, x + d * (RUN_H + KM)), YN, YNO, SEAT, HI + 1))
        panel = panel.fuse(xz(YN, YNO, knee(x, d, RUN_H)))
    for x0, su in ((W, 1), (X - W, -1)):                          # the cavity's north corners, rounded by the panel
        panel = panel.fuse(corner_fill(x0, YN, su, -1, W, SEAT))
    for a, b, e, d in sides:                                      # each block ends in a quarter cone (user,
        lid = lid.fuse(prism_yz([(A, SEAT), (A + RUN_S, SEAT), (A + RUN_S, LOW), (A, TOP)], min(a, e), max(b, e)))   # 2026-12-12)
    for x, d in hood:
        lid = lid.fuse(prism_xz([(x, SEAT), (x + d * RUN_H, SEAT), (x + d * RUN_H, LOW), (x, TOP)], YN - W, YNO))
    for c in cones():
        lid = lid.fuse(cone(*c))
    for x, y, z in j.LID_SCREWS:                                  # the blocks reach over the screw holes beside them
        lid = lid.cut(j.cyl(j.CLEAR, 100, (x, y, -10), (0, 0, 1)))
    for a, b, _, _ in sides:                                      # the lid down to the knees' rounds, under the band
        lid = lid.fuse(j.box(a, b, A - KM, BY, SEAT, HI))
    for x, d in hood:                                             # and under the hood
        lid = lid.fuse(j.box(min(x - d * RISER, x - d * KM), max(x - d * RISER, x - d * KM), YN, YNO, SEAT, HI))
    lid = lid.cut(tub).cut(panel)
    # Inside corner radii (user, 2026-12-09: "Yes, add radii"): the hood's inside corners here; the connector
    # cutouts' are in joint.keyed().
    tub, panel, lid = one(tub), one(panel), one(lid)
    tub = fillet(tub, [(W, W), (X - W, W)], 2, j.J["cavity_r"])              # the cavity's two front corners
    lid = fillet(lid, [(HX0 + RISER, HY0 + RISER), (HX1 - RISER, HY0 + RISER)], 2, j.J["inside_r"], zmax=HI + 0.01)
    lid = lip_corners(lid)
    tub, panel = under_board(tub, panel)
    g = gasket_groove()
    return {"Tub": one(tub.cut(g)), "NorthPanel": one(panel.cut(g)), "Lid": one(lid)}, len(j.LID_SCREWS)



def lip_corners(lid):
    """The lid's locating lip round the cavity's north corners and its lead-in (2026-12-15, as model.py's
    create_lid()): lip_gap from the walls, so its outside corners are CR - lip_gap about the cavity's corner centres
    and its inside corners inside_r; lip_chamfer at 45 degrees on its bottom outside edge."""
    g, lt, h, c = j.J["lip_gap"], j.LIP_T, j.LIP_H, j.J["lip_chamfer"]
    ro = CR - g
    z0 = SEAT - h
    for x0, su in ((W + g, 1), (X - W - g, -1)):
        y0 = YN - g
        sq = j.box(min(x0, x0 + su * ro), max(x0, x0 + su * ro), y0 - ro, y0, z0 - 1, SEAT)
        lid = lid.cut(sq.cut(j.cyl(2 * ro, h + 3, (x0 + su * ro, y0 - ro, z0 - 2), (0, 0, 1))))
    lid = one(lid)
    lid = fillet(lid, [(W + g + lt, YN - g - lt), (X - W - g - lt, YN - g - lt)], 2, j.J["inside_r"], zmax=SEAT + 0.01)
    edges = []
    for e in lid.Edges:
        b = e.BoundBox
        if abs(b.ZMin - z0) > 1e-6 or abs(b.ZMax - z0) > 1e-6:
            continue
        if e.Curve.TypeId == "Part::GeomLine":
            if (abs(b.XMin - b.XMax) < 1e-6 and min(abs(b.XMin - (W + g)), abs(b.XMin - (X - W - g))) < 1e-6) or \
                    (abs(b.YMin - b.YMax) < 1e-6 and abs(b.YMin - (YN - g)) < 1e-6):
                edges.append(e)
        elif e.Curve.TypeId == "Part::GeomCircle" and abs(e.Curve.Radius - ro) < 1e-6:
            edges.append(e)
    assert len(edges) == 6, len(edges)
    return lid.makeChamfer(c, edges)


def block_curve(P):
    """The S-curve that ends each side block (2026-12-15), west side, as model.py's side_blocks() draws it: from the
    block's inner face (xe, block_top) a convex arc, then a concave arc of block_fillet into the ledge's inside face
    (xl, block_foot), tangent to each other and vertical at both ends. Returns xe, xl, R1, c1, c2 and the point where
    the arcs meet."""
    xe, xl = W + P["block_w"], P["board_x0"] + P["ledge_w"]
    yt, yb, r2 = P["block_top"], P["block_foot"], P["block_fillet"]
    dx, dy = xe - xl, yt - yb
    r1 = (dx * dx + dy * dy) / (2 * dx) - r2                                # |c1 c2| = r1 + r2
    c1, c2 = (xe - r1, yt), (xl + r2, yb)
    L = math.dist(c1, c2)
    tp = (c1[0] + (c2[0] - c1[0]) * r1 / L, c1[1] + (c2[1] - c1[1]) * r1 / L)
    return xe, xl, r1, c1, c2, tp


def side_block(P, side):
    """One side block as a solid: side 1 west, -1 east (mirrored about the case's centre line)."""
    xe, xl, r1, c1, c2, tp = block_curve(P)
    yt, yb, r2, BZ = P["block_top"], P["block_foot"], P["block_fillet"], P["board_z0"]
    m = (lambda x: x) if side == 1 else (lambda x: X - x)
    V = lambda x, y: App.Vector(m(x), y, W)                                 # noqa: E731
    at = lambda c, r, a: V(c[0] + r * math.cos(a), c[1] + r * math.sin(a))  # noqa: E731
    a1 = math.atan2(tp[1] - c1[1], tp[0] - c1[0])
    a2 = math.atan2(tp[1] - c2[1], tp[0] - c2[0])
    pts = [V(W, YJ), V(xe, YJ), V(xe, yt)]
    edges = [Part.LineSegment(pts[0], pts[1]).toShape(), Part.LineSegment(pts[1], pts[2]).toShape(),
             Part.Arc(V(xe, yt), at(c1, r1, a1 / 2), V(*tp)).toShape(),
             Part.Arc(V(*tp), at(c2, r2, (a2 + math.pi) / 2), V(xl, yb)).toShape(),
             Part.LineSegment(V(xl, yb), V(xl, yb - 1)).toShape(),
             Part.LineSegment(V(xl, yb - 1), V(W, yb - 1)).toShape(),
             Part.LineSegment(V(W, yb - 1), pts[0]).toShape()]
    return Part.Face(Part.Wire(edges)).extrude(App.Vector(0, 0, BZ - W))

def under_board(tub, panel):
    """Under the board (2026-12-13, "try it all"; as model.py's under_board() and panel_ledge()): the ledge round
    the board's south, west and east edges, the standoffs with their M3 threads, pillar A under each output
    switch and pads B beside it, up to the joint; the panel's ledge under the north edge and its corners."""
    P = j.J
    BZ, lw = P["board_z0"], P["ledge_w"]
    ring = j.box(W, X - W, W, YJ, W, BZ).cut(
        rring(P["board_x0"] + lw, P["board_x1"] - lw, P["board_y0"] + lw, YN + 4, P["board_r"] - lw, W - 1, BZ + 1))
    add = [ring]
    y0 = P["board_y0"] + lw
    for u in ("u601", "u701", "u801"):
        x, y = P[f"{u}_x"], P[f"{u}_y"]
        add.append(j.box(x - P["pillar_w"] / 2, x + P["pillar_w"] / 2, y - P["pillar_l"] / 2, y + P["pillar_l"] / 2, W, P["pillar_top"]))
        add.append(j.box(x + P["hpw_x0"], x + P["hpw_x1"], y0, P["hpw_y1"], W, BZ - P["heat_pad_t"]))
        add.append(j.box(x + P["hpe_x0"], x + P["hpe_x1"], y0, P["hpe_y1"], W, BZ - P["heat_pad_t"]))
    for a in add:
        tub = tub.fuse(a)
    for side in (1, -1):                                                    # the side blocks (2026-12-14), after the ledge,
        tub = tub.fuse(side_block(P, side))                                 # each ending in an S-curve (2026-12-15)
    tub = tub.removeSplitter()
    for m in MOUNTS:
        tub = tub.cut(j.tap(P["m3_depth"], (P[f"{m}_x"], P[f"{m}_y"], BZ - P["m3_depth"]), (0, 0, 1), d=j.M3_MODEL))
    panel = panel.fuse(j.box(W, X - W, YJ, YN, W, BZ).cut(                    # its own floor's ledge, round the
        rring(P["board_x0"] + lw, P["board_x1"] - lw, P["board_y0"] + lw, P["board_y1"] - lw,   # board's north corners
              P["board_r"] - lw, W - 1, BZ + 1)))
    bw = P["block_w"]
    panel = panel.fuse(j.box(W, W + bw, YJ, YN, W, BZ)).fuse(j.box(X - W - bw, X - W, YJ, YN, W, BZ)).removeSplitter()
    yl = P["board_y1"] - lw
    panel = fillet(panel, [(W + bw, yl), (X - W - bw, yl)], 2, P["block_r"], zmax=BZ + 0.01)
    return tub.removeSplitter(), panel.removeSplitter()


def cones():
    """The four quarter cones that end the lid's sloped blocks: (cx, cy, su, sv, ru, rv) as cone() takes them; the
    side walls' (beside the band) first, then the hood's."""
    A, yn = j.BAND["y1"], YN - W
    return [(2 * W, A, 1, 1, HIP, RUN_S), (X - 2 * W, A, -1, 1, HIP, RUN_S),
            (HX0, yn, -1, -1, RUN_H, RUN_H), (HX1, yn, 1, -1, RUN_H, RUN_H)]


def cone(cx, cy, su, sv, ru, rv):
    """The quarter cone that ends a sloped block: apex at (cx, cy) on the band's top, base on the low lid's top a
    quarter ellipse about the point under it, radius ru along x toward su and rv along y toward sv."""
    if abs(ru - rv) < 1e-9:
        base = Part.Circle(V(cx, cy, LOW), V(0, 0, 1), ru).toShape()
    else:                                                         # Part.Ellipse(major vertex, minor vertex, centre)
        pu, pv = V(cx + ru, cy, LOW), V(cx, cy + rv, LOW)
        base = Part.Ellipse(*((pu, pv) if ru > rv else (pv, pu)), V(cx, cy, LOW)).toShape()
    c = Part.makeLoft([Part.Wire(base), Part.Vertex(V(cx, cy, TOP))], True, True)   # not a scaled cone: its base
    # face turns into a B-spline, and the lid fused with it is not a valid solid
    quad = j.box(min(cx, cx + su * (ru + 1)), max(cx, cx + su * (ru + 1)),
                 min(cy, cy + sv * (rv + 1)), max(cy, cy + sv * (rv + 1)), LOW - 1, TOP + 1)
    return c.common(quad)


def lid_round_points():
    """[(radius, [a point on each lid edge rounded at that radius])] for the one Fusion fillet that rounds the lid's
    outside (tangent chains followed), as fusion/model.py's lid_rounds() lists them. For checks/against_reference.py."""
    A, mid, HP_, RS, RH = j.BAND["y1"], (TOP + LOW) / 2, HIP, RUN_S, RUN_H
    yn, yno = YN - W, YNO
    ys = yn - RH                                                  # the hood's cones end here
    hx0, hx1, hy0 = HX0, HX1, HY0
    knees = [((-R + 2 * W) / 2, A, TOP), (X + (R - 2 * W) / 2, A, TOP), (hx0, (yn + yno) / 2, TOP), (hx1, (yn + yno) / 2, TOP),
             ((-R + 2 * W) / 2, A + RS, LOW), (X + (R - 2 * W) / 2, A + RS, LOW),
             (hx0 - RH, (yn + yno) / 2, LOW), (hx1 + RH, (yn + yno) / 2, LOW)]
    pts = [(X / 2, A, TOP), (hx0, (hy0 + yn) / 2, TOP), (hx1, (hy0 + yn) / 2, TOP), ((hx0 + hx1) / 2, hy0, TOP),
           (hx0, hy0, mid), (hx1, hy0, mid),
           (2 * W + HP_ / 2, A, mid), (X - 2 * W - HP_ / 2, A, mid), (hx0, (ys + yn) / 2, mid), (hx1, (ys + yn) / 2, mid),
           (X / 2, A, LOW), (hx0, (hy0 + ys) / 2, LOW), (hx1, (hy0 + ys) / 2, LOW), ((hx0 + hx1) / 2, hy0, LOW)]
    return [(LKR, knees), (j.J["top_round_r"], pts)]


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
