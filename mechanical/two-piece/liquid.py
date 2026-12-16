"""Versions 3 and 4 (2026-12-16), the two-piece cases with a liquid gasket and no O-ring, as plain FreeCAD solids built
from boxes and prisms on their own (not from the Fusion model): what the designs were worked out on and what checks the
Fusion bodies. Run with freecadcmd; writes build/two-piece/liquid/<case>-<body>.step. The lid's outside rounds and the
outside chamfers are Fusion's alone. Figures: variants.py's WEDGE and SEALED.

    wedge   the tub's top is one plane falling 14 degrees to the north; the cover (lid and north wall) slides on and closes
            it like a wedge, and its north wall closes on the tub's end face at the same moment
    sealed  the clamshell with a plain flat joint; after it is closed a ring of sealant is laid in a recess round each
            connector, from outside, across the joint"""
import math
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
os.environ["NODE60_REF_LIB"] = "1"
sys.path.insert(0, str(HERE))
import FreeCAD as App  # noqa: E402
import Part  # noqa: E402
import reference as r  # noqa: E402
import variants  # noqa: E402

V, box, cyl, tap, one, fillet, s, j = r.V, r.box, r.cyl, r.tap, r.one, r.fillet, r.s, r.j
X, W, R, SEAT, HI, LOW, YN, YNO, YF, FZ, TOP, A, BY = (getattr(r, k) for k in "X W R SEAT HI LOW YN YNO YF FZ TOP A BY".split())
RISER, HX0, HX1, CR = r.RISER, r.HX0, r.HX1, r.CR
OUT = HERE.parent / "build" / "two-piece" / "liquid"
PW, PS = variants.params("wedge"), variants.params("sealed")
T = PW["wedge_t"]
zr = lambda y: PW["wedge_z"] - T * (y - W)                 # noqa: E731  the wedge's plane
YS = YF + PW["step_t"]                                     # the front step's inner face


def upright(sh, pts, rad, z0=-1e9, z1=1e9):
    """Round the upright edges standing at the plan points."""
    es = [e for e in sh.Edges if len(e.Vertexes) == 2 and abs(e.BoundBox.XLength) < 1e-6 and abs(e.BoundBox.YLength) < 1e-6
          and e.BoundBox.ZMin >= z0 and e.BoundBox.ZMax <= z1
          and any(abs(e.Vertexes[0].X - x) < 1e-6 and abs(e.Vertexes[0].Y - y) < 1e-6 for x, y in pts)]
    assert len(es) == len(pts), f"{len(es)} edges for {len(pts)}"
    return sh.makeFillet(rad, es)


def hood(P, z0, y1):
    """The hood's hollow to the north wall's inside at y1, its side walls cut back beside the T1S flanges."""
    y0, rx = P["hood_y0"] + RISER, P["relief_x"]
    a = upright(box(HX0 + RISER, HX1 - RISER, y0, y1 - P["relief_r"], z0, HI), [(HX0 + RISER, y0), (HX1 - RISER, y0)], P["inside_r"])
    u0, u1, v0 = HX0 + RISER - rx, HX1 - RISER + rx, y1 - P["relief_y"]
    return a.fuse(upright(box(u0, u1, v0, y1, z0, HI), [(u0, v0), (u1, v0), (u0, y1), (u1, y1)], P["relief_r"])).removeSplitter()


def wedge_screws():
    """(x, y) of the lid screws, (x, z) of those through the north wall."""
    P, a = PW, PW["screw_in"]
    mids = [(u["x"] + v["x"]) / 2 for u, v in zip(j.FRONT, j.FRONT[1:])]
    lid = [(x, -a) for x in [-a, *mids, X + a]] + [(x, P[f"wscrew_y{k}"]) for x in (-a, X + a) for k in (1, 2, 3, 4)]
    xs = (P["panel_screw_x1"], P["panel_screw_x2"], X / 2, X - P["panel_screw_x2"], X - P["panel_screw_x1"])
    return lid, [(x, P[f"wend_z{k}"]) for x in (-a, X + a) for k in (1, 2)] + [(x, P["wfloor_z"]) for x in xs]


def end_chamfer(P):
    """The inside edge of the tub's north face: down each side wall, along its block's top, down the block's side and
    along the floor's rib, seal_w back on the face and seal_d into the edge's other side."""
    cw, cd, zb, zr_, xb = P["seal_w"], P["seal_d"], P["board_z0"], P["wrib_z"], W + P["block_w"]
    out = []
    for mir in (0, 1):
        def up(x, z0, z1):                                   # an upright edge at x, the metal on its low-x side
            w = Part.makePolygon([V(x - cw, YN, z0), V(x, YN - cd, z0), V(x, YN, z0), V(x - cw, YN, z0)])
            return Part.Face(w).extrude(V(0, 0, z1 - z0))

        def flat(z, x0, x1):                                 # a level edge at z, the metal under it
            w = Part.makePolygon([V(x0, YN, z - cw), V(x0, YN - cd, z), V(x0, YN, z), V(x0, YN, z - cw)])
            return Part.Face(w).extrude(V(x1 - x0, 0, 0))
        q = up(W, zb - cw, 60).fuse(flat(zb, W, xb)).fuse(up(xb, zr_ - cw, zb)).fuse(flat(zr_, xb, X / 2 + 1))
        out.append(q if not mir else q.mirror(V(X / 2, 0, 0), V(1, 0, 0)))
    return out


def wedge_tub():
    P = PW
    BZ, lw, cw, cd = P["board_z0"], P["ledge_w"], P["seal_w"], P["seal_d"]
    n = math.hypot(1, T)
    t = s.prism_yz([(YF, FZ), (YN, FZ), (YN, zr(YN)), (YS, zr(YS)), (YS, TOP), (YF, TOP)], -R, X + R)
    t = t.cut(box(W, X - W, W, YN + 1, W, 61))
    t = upright(t, [(W, W), (X - W, W)], CR)
    ring = box(W, X - W, W, YN, W, BZ).cut(s.rring(P["board_x0"] + lw, P["board_x1"] - lw, P["board_y0"] + lw, YN + 4, P["board_r"] - lw, W - 1, BZ + 1))
    for a in [ring, box(W, X - W, YN - P["wrib_t"], YN, W, P["wrib_z"])] + r.under(P, YN):
        t = t.fuse(a)
    t = t.removeSplitter()
    for c in j.FRONT:
        for k in r.slot(c, YF, W):
            t = t.cut(k)
    t = r.board_threads(t, P)
    lid, end = wedge_screws()
    D, up = P["thread"], P["tap_up"]
    for x, y in lid:
        t = t.cut(tap(D + up, (x, y, zr(y) - D), (0, 0, 1)))
    for x, z in end:
        t = t.cut(tap(D, (x, YN - D, z), (0, 1, 0)))
    # the top edge at the north end, then the inside chamfer: the edge's other side seal_d along it, square to the edge
    e = P["end_ease"]
    t = t.cut(s.prism_yz([(YN - e / n, zr(YN - e / n)), (YN - e / n, 40), (YN + 1, 40), (YN + 1, zr(YN) - e), (YN, zr(YN) - e)], -R - 1, X + R + 1))
    q = lambda y: [(W - cw, y, zr(y)), (W + .01, y, zr(y) + .01), (W + .01, y, zr(y) - cd * n * (1 + .01 / cw))]   # noqa: E731
    loft = lambda a, b: Part.makeLoft([Part.makePolygon([V(*p) for p in w + w[:1]]) for w in (a, b)], True, True)       # noqa: E731
    k = loft(q(W + CR), q(YN + 1))
    for m in (k, k.mirror(V(X / 2, 0, 0), V(1, 0, 0))):
        t = t.cut(m)
    t = t.cut(s.prism_yz([(W - cw / n, zr(W - cw / n)), (W + .01, zr(W) + .01), (W + .01, zr(W) - cd - .01 * (cd + cw / n * T) / (cw / n))], W + CR, X - W - CR))
    for k in end_chamfer(P):
        t = t.cut(k)
    return one(t)


def rail_top(P):
    """The cover's outside over the side walls, (y, z) from the band to the low lid."""
    q, y0, y1, y2 = P["rail_t"], P["rail_y0"], P["rail_y1"], P["rail_y2"]
    ye = W + (P["wedge_z"] + q - LOW) / T
    return [(A - 1, zr(A - 1) + q), (y0, zr(y0) + q), (y1, zr(y0) + q), (y2, zr(y2) + q), (ye, LOW)]


def wedge_cover():
    P = PW
    fe, g = YS + P["step_gap"], P["rail_gap"]
    c = box(-R, X + R, fe, YNO, SEAT, LOW).fuse(box(-R, X + R, YN, YNO, FZ, SEAT))
    c = c.fuse(box(-R, X + R, fe, A, SEAT, TOP)).fuse(box(HX0, HX1, P["hood_y0"], YNO, SEAT, TOP))
    top = rail_top(P)
    for x0, x1 in ((-R, 2 * W), (X - 2 * W, X + R)):
        c = c.fuse(s.prism_yz(top + [(top[-1][0], SEAT), (A - 1, SEAT)], x0, x1))
    for x0, x1 in ((-R, W), (X - W, X + R)):                 # the skirts: down to the plane where it is under the low lid
        ya = W + (P["wedge_z"] - SEAT) / T
        c = c.fuse(s.prism_yz([(ya, SEAT), (YN, zr(YN)), (YN, SEAT)], x0, x1))
    c = c.cut(upright(upright(box(W, X - W, W, BY, 0, HI), [(W, W), (X - W, W)], CR), [(W, BY), (X - W, BY)], P["inside_r"]))
    c = c.cut(hood(P, SEAT - 1, YN))
    yc = W + CR
    c = c.cut(s.prism_yz([(YF - 1, zr(YF - 1)), (yc, zr(yc)), (yc, 0), (YF - 1, 0)], -R - 1, X + R + 1))
    for x0, x1 in ((-R - 1, W), (X - W, X + R + 1)):
        c = c.cut(s.prism_yz([(W - 1, zr(W - 1)), (YN, zr(YN)), (YN, 0), (W - 1, 0)], x0, x1))
    ya = W + (P["wedge_z"] - SEAT) / T
    for x0, x1 in ((W - .01, W + g), (X - W - g, X - W + .01)):
        c = c.cut(s.prism_yz([(W - 1, zr(W - 1)), (ya, SEAT), (W - 1, SEAT)], x0, x1))
    ld = P["rail_lead"]                                      # the rails' lead-in: under the band's riser to where they end
    for x, sg in ((W + g, 1), (X - W - g, -1)):
        w = Part.makePolygon([V(x, BY, SEAT - .5), V(x + sg * (ld + .5), BY, SEAT - .5), V(x, BY, SEAT + ld), V(x, BY, SEAT - .5)])
        yl = W + (P["wedge_z"] - SEAT - ld) / T
        c = c.cut(Part.Face(w).extrude(V(0, yl - BY, 0)))
    c = r.receptacles(c)
    for q in j.BACK:
        for k in r.slot(q, YN, YNO):
            c = c.cut(k)
    lid, end = wedge_screws()
    for x, y in lid:
        c = c.cut(cyl(P["clear_d"], 60, (x, y, 5), (0, 0, 1)))
    for x, z in end:
        c = c.cut(cyl(P["clear_d"], 40, (x, YN - 1, z), (0, 1, 0)))
    c = one(c)
    fr = P["front_ease"]                                     # the inside front edge, broken
    n = math.hypot(1, T)
    c = c.cut(s.prism_yz([(W - fr / n, zr(W - fr / n)), (W, zr(W) + fr), (W + .5, zr(W) + fr), (W + .5, zr(W) - 1), (W - fr / n, zr(W - fr / n) - 1)], W + CR, X - W - CR))
    c = upright(c, [(W, YN), (X - W, YN)], P["inside_r"], z1=SEAT + 1e-6)
    return one(c)


def outline(x0, x1, y0, y1, rad, z):
    b = s.rring(x0, x1, y0, y1, rad, z, z + 1)
    return [f for f in b.Faces if abs(f.BoundBox.ZMax - z) < 1e-6][0].OuterWire


def sealed_screws():
    """(x, y, top height) of the screws down through the shell's walls into the tray."""
    P, a = PS, PS["screw_in"]
    yf, yn = -P["front_screw"], YN + P["north_screw"]
    mids = [(u["x"] + v["x"]) / 2 for u, v in zip(j.FRONT, j.FRONT[1:])]
    out = [(x, yf, TOP) for x in [-a, *mids, X + a]] + [(x, P["lid_screw_y1"], TOP) for x in (-a, X + a)]
    out += [(x, P[f"lid_screw_y{k}"], LOW) for x in (-a, X + a) for k in (2, 3)]
    out += [(x, yn, LOW) for x in (-a, P["north_x1"], P["north_x2"], X - P["north_x2"], X - P["north_x1"], X + a)]
    return out + [((HX0 + HX1) / 2, yn, TOP)]


def moats():
    """The recess round each connector: (box from outside, wall side)."""
    P, ZJ, out = PS, PS["joint_z"], []
    d, dt, big = P["moat_d"], P["moat_d_t1s"], 1.0
    for q, key, y0, y1 in [(q, "at13", YF - big, YF + d) for q in j.FRONT] + [(q, "atm13", YNO - dt, YNO + big) for q in j.BACK]:
        hw = P[f"{key}_holes"] / 2 + P["moat_m"]
        a = P[f"{key}_z"] - P[f"{key}_near"]
        out.append(j.rbox(q["x"] - hw, q["x"] + hw, y0, y1, ZJ - P["moat_lo"], a + P[f"{key}_total"] + P["moat_hi"], P["moat_r"], P["moat_r"]))
    return out


def sealed_case():
    P = PS
    BZ, lw, ZJ, ZB, b, cw, cd = (P[k] for k in ("board_z0", "ledge_w", "joint_z", "back_z", "seal_back", "seal_w", "seal_d"))
    screws, pins = sealed_screws(), [(x, P["pin_y"]) for x in (-P["screw_in"], X + P["screw_in"])]
    wide = lambda z0, z1: s.rring(W, X - W, W - b, YN + b, CR, z0, z1)                                                  # noqa: E731
    t = box(-R, X + R, YF, YNO, FZ, ZJ).cut(s.rring(W, X - W, W, YN, CR, W, ZJ + 1)).cut(wide(ZB, ZJ + 1))
    inside = s.rring(W, X - W, W, YN, CR, W, BZ)
    t = t.fuse(inside.cut(s.rring(P["board_x0"] + lw, P["board_x1"] - lw, P["board_y0"] + lw, P["board_y1"] - lw, P["board_r"] - lw, W - 1, BZ + 1)))
    for a in r.under(P, YN):
        t = t.fuse(a.common(inside))
    t = one(t)
    yl = P["board_y1"] - lw
    t = fillet(t, [(W + P["block_w"], yl), (X - W - P["block_w"], yl)], 2, P["block_r"], zmax=BZ + 0.01)
    t = r.board_threads(t, P)
    for x, y, _ in screws:
        t = t.cut(tap(P["thread"], (x, y, ZJ - P["thread"]), (0, 0, 1)))
    for x, y in pins:
        t = t.cut(cyl(P["pin_d"], P["pin_h"], (x, y, ZJ - P["pin_h"]), (0, 0, 1)))
    t = t.cut(Part.makeLoft([outline(W, X - W, W - b, YN + b, CR, ZJ - cd), outline(W - cw, X - W + cw, W - b - cw, YN + b + cw, CR + cw, ZJ)], True, True))
    c = box(-R, X + R, YF, YNO, ZJ, LOW).fuse(box(-R, X + R, YF, A, ZJ, TOP)).fuse(box(HX0, HX1, P["hood_y0"], YNO, ZJ, TOP))
    c = c.cut(wide(ZJ - 1, SEAT))
    band = box(W, X - W, W - b, BY, ZJ - 1, HI)
    band = fillet(band, [(W, W - b), (X - W, W - b)], 2, CR)
    band = fillet(band, [(W, BY), (X - W, BY)], 2, P["inside_r"])
    c = c.cut(band).cut(hood(P, ZJ - 1, YN + b))
    c = r.receptacles(c)
    for q, y0, y1 in [(q, YF, W) for q in j.FRONT] + [(q, YN, YNO) for q in j.BACK]:
        for k in r.slot(q, y0, y1, to=ZJ):
            c = c.cut(k)
    for x, y, z in screws:
        c = c.cut(cyl(P["clear_d"], 60, (x, y, ZJ - 1), (0, 0, 1)))
    for x, y in pins:
        c = c.cut(cyl(P["pin_d"], P["pin_h"], (x, y, ZJ), (0, 0, 1)))
    for k in moats():
        t, c = t.cut(k), c.cut(k)
    return {"Tray": one(t), "Shell": one(c)}


CASES = {"wedge": lambda: {"Tub": wedge_tub(), "Cover": wedge_cover()}, "sealed": sealed_case}
if __name__ in ("__main__", "liquid") and not os.environ.get("NODE60_LIQ_LIB"):
    OUT.mkdir(parents=True, exist_ok=True)
    for case in os.environ.get("NODE60_CASE", "wedge sealed").split():
        for n, sh in CASES[case]().items():
            bb = sh.BoundBox
            print(f"LIQ {case} {n}: {sh.ShapeType} valid {sh.isValid()} solids {len(sh.Solids)} {sh.Volume / 1000:.1f} cm3 z {bb.ZMin:.1f}..{bb.ZMax:.1f}", flush=True)
            sh.exportStep(str(OUT / f"{case}-{n.lower()}.step"))
