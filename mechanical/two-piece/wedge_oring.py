"""Version 5 (2026-12-16), the wedge with an O-ring, as plain FreeCAD solids built on their own (not from the Fusion
model), like reference.py and liquid.py, whose helpers it uses. Run with freecadcmd; writes
build/two-piece/reference/wedge_oring-<body>.step. Figures: variants.py's WEDGE_ORING and slopes()."""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIB = os.environ.get("NODE60_WO_LIB")
os.environ["NODE60_LIQ_LIB"] = os.environ["NODE60_REF_LIB"] = "1"
sys.path.insert(0, str(HERE))
import Part  # noqa: E402
import liquid as L  # noqa: E402
import variants  # noqa: E402

P, r, s, j, V = variants.params("wedge_oring"), L.r, L.s, L.j, L.V
box, cyl, tap, one = L.box, L.cyl, L.tap, L.one
X, W, R, SEAT, HI, LOW, YN, YNO, YF, FZ, TOP, A, BY, YS, CR = (getattr(L, k) for k in "X W R SEAT HI LOW YN YNO YF FZ TOP A BY YS CR".split())
GL, GW, GD, KR = r.GL, r.GW, r.GD, r.KR
YB, ZB, T1, T2 = P["bend_y"], P["bend_z"], P["wedge_t"], P["wedge_t2"]
OUT = HERE.parent / "build" / "two-piece" / "reference"


def z(y):
    """The tub's top at y, its rounds apart."""
    return ZB - (y - YB) * (T1 if y < YB else T2)


def section(y0):
    """The tub's side in section (y, z) from y0 on, its top rounded at the bend and over the north edge."""
    return s.rounded([(y0, FZ), (YN, FZ), (YN, z(YN)), (YB, ZB), (y0, z(y0))], {2: KR, 3: P["bend_r"]})


def screws():
    a = R / 2
    mids = [(u["x"] + v["x"]) / 2 for u, v in zip(j.FRONT, j.FRONT[1:])]
    lid = [(x, -a) for x in [-a, *mids, X + a]] + [(x, P[f"wscrew_y{k}"]) for x in (-a, X + a) for k in (1, 2, 3, 4)]
    return lid, r.cover_screws(dict(P, lid_screw_y4=0))[1]


def groove():
    """The groove's cut: the front and its two corners square down into the first slope, each side in its own section
    over the bend and the north edge, the north end as version 1 has it."""
    parts, cz = r.end_groove(P)
    go, gi, n1, yc = W - GL - GW, W - GL, P["wedge_n"], W + CR
    ring = s.rring(go, X - go, go, 200, CR + GL + GW, 0, 60).cut(s.rring(gi, X - gi, gi, 190, CR + GL, -1, 100))
    g1 = lambda y: ZB - (y - YB) * T1 - GD * n1                       # noqa: E731
    parts.append(ring.common(s.prism_yz([(-9, g1(-9)), (yc, g1(yc)), (yc, 60), (-9, 60)], -R, X + R)))
    g2 = lambda y: ZB - (y - YB) * T2 - GD * P["wedge_n2"]            # noqa: E731
    yg = P["gbend_y"]
    side = s.rounded([(yc, 60), (yc, g1(yc)), (yg, g1(yg)), (YN - GD, g2(YN - GD)), (YN - GD, cz), (YN + 1, cz), (YN + 1, 60)],
                     {2: P["bend_r"] + GD, 3: KR - GD})
    return parts + [s.yz(a, b, side) for a, b in ((go, gi), (X - gi, X - go))]


def tub():
    BZ, lw = P["board_z0"], P["ledge_w"]
    t = s.yz(-R, X + R, section(YF)).fuse(box(-R, X + R, YF, YS, FZ, TOP))
    t = t.cut(box(W, X - W, W, YN + 1, W, 61))
    t = L.upright(one(t), [(W, W), (X - W, W)], CR)
    ring = box(W, X - W, W, YN, W, BZ).cut(s.rring(P["board_x0"] + lw, P["board_x1"] - lw, P["board_y0"] + lw, YN + 4, P["board_r"] - lw, W - 1, BZ + 1))
    for a in [ring, box(W, X - W, YN - P["end_rib_t"], YN, W, P["end_rib_z"])] + r.under(P, YN):
        t = t.fuse(a)
    t = t.removeSplitter()
    for c in j.FRONT:
        for k in r.slot(c, YF, W):
            t = t.cut(k)
    t = r.board_threads(t, P)
    lid, end = screws()
    D, up = P["thread"], P["tap_up"]
    for x, y in lid:
        t = t.cut(tap(D + up, (x, y, z(y) - D), (0, 0, 1)))
    for x, h in end:
        t = t.cut(tap(D, (x, YN - D, h), (0, 1, 0)))
    for k in groove():
        t = t.cut(k)
    return one(t)


def rail_top():
    q, y0, y1 = P["rail_t"], P["rail_y0"], P["rail_y1"]
    return [(A - 1, z(A - 1) + q), (y0, z(y0) + q), (y1, z(y0) + q), (YB, ZB + q), (YB + (ZB + q - LOW) / T2, LOW)]


def cover():
    fe, g = YS + P["step_gap"], P["rail_gap"]
    ya = YB + (ZB - SEAT) / T2                                         # the top passes the low lid's underside here
    c = box(-R, X + R, fe, YNO, SEAT, LOW).fuse(box(-R, X + R, YN, YNO, FZ, SEAT))
    c = c.fuse(box(-R, X + R, fe, A, SEAT, TOP)).fuse(box(L.HX0, L.HX1, P["hood_y0"], YNO, SEAT, TOP))
    top = rail_top()
    for x0, x1 in ((-R, 2 * W), (X - 2 * W, X + R)):
        c = c.fuse(s.prism_yz(top + [(top[-1][0], SEAT), (A - 1, SEAT)], x0, x1))
    for x0, x1 in ((-R, W), (X - W, X + R)):                           # the skirts, down past the tub's round at the end
        c = c.fuse(box(x0, x1, ya - 3, YN, P["end_z"] - KR, SEAT))
    c = c.cut(L.upright(L.upright(box(W, X - W, W, BY, 0, HI), [(W, W), (X - W, W)], CR), [(W, BY), (X - W, BY)], P["inside_r"]))
    c = c.cut(L.hood(P, SEAT - 1, YN))
    yc = W + CR
    c = c.cut(s.prism_yz([(YF - 1, z(YF - 1)), (yc, z(yc)), (yc, 0), (YF - 1, 0)], -R - 1, X + R + 1))
    for x0, x1 in ((-R - 1, W), (X - W, X + R + 1)):
        c = c.cut(s.yz(x0, x1, section(W - 1)))
    for x0, x1 in ((W - .01, W + g), (X - W - g, X - W + .01)):
        c = c.cut(s.prism_yz([(W, z(W)), (YB, ZB), (ya, SEAT), (W, SEAT)], x0, x1))
    ld = P["rail_lead"]
    yl = YB + (ZB - SEAT - ld) / T2
    for x, sg in ((W + g, 1), (X - W - g, -1)):
        w = Part.makePolygon([V(x, BY, SEAT - .5), V(x + sg * (ld + .5), BY, SEAT - .5), V(x, BY, SEAT + ld), V(x, BY, SEAT - .5)])
        c = c.cut(Part.Face(w).extrude(V(0, yl - BY, 0)))
    c = r.receptacles(c)
    for q in j.BACK:
        for k in r.slot(q, YN, YNO):
            c = c.cut(k)
    lid, end = screws()
    for x, y in lid:
        c = c.cut(cyl(P["clear_d"], 60, (x, y, 5), (0, 0, 1)))
    for x, h in end:
        c = c.cut(cyl(P["clear_d"], 40, (x, YN - 1, h), (0, 1, 0)))
    fr, n = P["front_ease"], P["wedge_n"]
    c = one(c).cut(s.prism_yz([(W - fr / n, z(W - fr / n)), (W, z(W) + fr), (W + .5, z(W) + fr), (W + .5, z(W) - 1), (W - fr / n, z(W - fr / n) - 1)], W + CR, X - W - CR))
    return one(L.upright(one(c), [(W, YN), (X - W, YN)], P["inside_r"], z1=SEAT + 1e-6))


if __name__ in ("__main__", "wedge_oring") and not LIB:
    OUT.mkdir(parents=True, exist_ok=True)
    for n, sh in (("tub", tub()), ("cover", cover())):
        bb = sh.BoundBox
        print(f"WO {n}: {sh.ShapeType} valid {sh.isValid()} solids {len(sh.Solids)} {sh.Volume / 1000:.1f} cm3 z {bb.ZMin:.1f}..{bb.ZMax:.1f}", flush=True)
        sh.exportStep(str(OUT / f"wedge_oring-{n}.step"))
