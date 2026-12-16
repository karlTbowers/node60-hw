"""The two-piece cases as plain FreeCAD solids, built from boxes and arcs on their own (not from the Fusion model):
what checks the Fusion bodies, and what the designs were worked out on. Run with freecadcmd; writes
build/two-piece/reference/<body>.step. The lid's outside rounds and the outside chamfers are Fusion's alone."""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "joint-study")]
os.environ["NODE60_JOINT_LIB"] = "1"
import FreeCAD as App  # noqa: E402
import Part  # noqa: E402
import joint as j  # noqa: E402
import seal as s  # noqa: E402
import variants  # noqa: E402

V, box, cyl, tap, one, fillet = App.Vector, j.box, j.cyl, j.tap, s.one, s.fillet
X, W, R, SEAT, HI, LOW, YN, YNO, YF, FZ, TOP = s.X, s.W, s.R, s.SEAT, s.HI, s.LOW, s.YN, s.YNO, j.YF, j.FZ, s.TOP
A, BY, RISER, HX0, HX1 = j.BAND["y1"], s.BY, s.RISER, s.HX0, s.HX1
GL, GW, GD, CR, KR = s.GL, s.GW, s.GDP, s.CR, s.KR
OUT = HERE.parent / "build" / "two-piece" / "reference"
REC = [c for c in j.S["cutouts"] if c["face"] == "top"]


def slot(c, y0, y1, drop=0.0, to=None):
    """A wall connector's cutout: j.keyed()'s, its slot's bottom `drop` lower, or open down to height `to`."""
    t = j.S["cutout_types"][c["type"]]
    out = j.keyed(c, y0, y1, True)
    a, b, hw = c["z"] - t["near"], c["z"] - t["near"] + t["full"], t["width"] / 2
    hi = t["corner"] if c["type"] == "AT13" else j.J["cutout_small_r"]
    if drop:
        out[0] = j.rbox(c["x"] - hw, c["x"] + hw, y0, y1, a - drop, b, t["corner"], hi)
    if to is not None:
        out[0] = out[0].fuse(box(c["x"] - hw, c["x"] + hw, y0, y1, to - 1, a + t["corner"] + 0.5)).removeSplitter()
    return out


def under(P, yn):
    """Everything the floor holds up under the board, as the three-piece case has it, the side blocks run to yn."""
    BZ, lw = P["board_z0"], P["ledge_w"]
    add, y0 = [], P["board_y0"] + lw
    for u in ("u601", "u701", "u801"):
        x, y = P[f"{u}_x"], P[f"{u}_y"]
        add.append(box(x - P["pillar_w"] / 2, x + P["pillar_w"] / 2, y - P["pillar_l"] / 2, y + P["pillar_l"] / 2, W, P["pillar_top"]))
        add.append(box(x + P["hpw_x0"], x + P["hpw_x1"], y0, P["hpw_y1"], W, BZ - P["heat_pad_t"]))
        add.append(box(x + P["hpe_x0"], x + P["hpe_x1"], y0, P["hpe_y1"], W, BZ - P["heat_pad_t"]))
    for side, x0 in ((1, W), (-1, X - W - P["block_w"])):
        add.append(s.side_block(P, side))
        add.append(box(x0, x0 + P["block_w"], s.YJ - 1, yn, W, BZ))
    return add


def board_threads(body, P):
    for m in s.MOUNTS:
        body = body.cut(tap(P["m3_depth"], (P[f"{m}_x"], P[f"{m}_y"], P["board_z0"] - P["m3_depth"]), (0, 0, 1), d=j.M3_MODEL))
    return body


def receptacles(body):
    """The lid's four receptacles: pads, holes, blind threads (as joint.py's lid())."""
    for c in REC:
        body = body.fuse(j.pad(c))
    for c in REC:
        body = body.cut(cyl(j.S["cutout_types"][c["type"]]["d"], 60, (c["x"], c["y"], 0), (0, 0, 1)))
        h, dp = j.S["cutout_types"][c["type"]]["screw_square"] / 2, j.J["rec_hole"]
        for dx in (-h, h):
            for dy in (-h, h):
                body = body.cut(tap(dp, (c["x"] + dx, c["y"] + dy, LOW - dp), (0, 0, 1)))
    return body


def hood_inside(P, z0):
    """The hood's hollow, to the north wall: its side walls cut back relief_x beside the T1S flanges."""
    y0, rx = P["hood_y0"] + RISER, P["relief_x"]
    a = box(HX0 + RISER, HX1 - RISER, y0, YN, z0, HI)
    a = fillet(a, [(HX0 + RISER, y0), (HX1 - RISER, y0)], 2, P["inside_r"])
    b = box(HX0 + RISER - rx, HX1 - RISER + rx, YN - P["relief_y"], YN, z0, HI)
    b = b.makeFillet(P["relief_r"], [e for e in b.Edges if abs(e.Vertexes[0].Point.z - e.Vertexes[1].Point.z) > 1e-6])
    return a.fuse(b).removeSplitter()


# ---------------------------------------------------------------- option 1: tub and sliding cover
def end_groove(P):
    """The groove on the tub's north end: GD deep in the face y YN, down each side wall's end and across the rib over
    the floor, GL from the cavity; corners end_r inside."""
    r, zi = P["end_r"], P["end_rib_z"] - GL
    cx, cz = W - GL + r, zi + r
    parts = [box(cx, X - cx, YN - GD, YN + 1, zi - GW, zi)]
    for m, q in ((1, -1), (-1, 1)):
        c = cx if m == 1 else X - cx
        ring = cyl(2 * (r + GW), GD + 1, (c, YN - GD, cz), (0, 1, 0)).cut(cyl(2 * r, GD + 3, (c, YN - GD - 1, cz), (0, 1, 0)))
        parts.append(ring.common(box(min(c, c + q * 20), max(c, c + q * 20), YN - GD, YN + 1, cz - 20, cz)))
    return parts, cz


def side_groove(P, x0, x1, cz):
    """Each side wall's run: level under the band, down its slope, level, over the north end's knee and down."""
    sl = P["slope_side_run"]
    theta = s.math.atan2(HI - SEAT, sl)
    k = GD * (1 - s.math.cos(theta)) / s.math.sin(theta)
    pts = [(W + CR, HI + 1), (W + CR, HI - GD), (A - k, HI - GD), (A + sl - k, SEAT - GD), (YN - GD, SEAT - GD),
           (YN - GD, cz), (YN + 1, cz), (YN + 1, HI + 1)]
    return s.yz(x0, x1, s.rounded(pts, {2: KR - GD, 3: KR + GD, 4: KR - GD}))


def side_section(y_end):
    """A side wall's top in section (y, z): level, sloped, level, the knee at its north end."""
    sl = j.J["slope_side_run"]
    pts = [(YF, FZ), (YF, HI), (A, HI), (A + sl, SEAT), (y_end, SEAT), (y_end, FZ)]
    return s.rounded(pts, {2: KR, 3: KR, 4: KR})


def cover_screws(P):
    """(x, y, seat height) of the cover's lid screws, and (x, z) of the screws through its north wall."""
    lid = [t for t in j.LID_SCREWS if t[1] < YN]
    lid += [(x, P["lid_screw_y4"], SEAT) for x in (-R / 2, X + R / 2)]
    end = [(x, P[f"end_screw_z{k}"]) for x in (-R / 2, X + R / 2) for k in (1, 2)]
    x1, x2 = P["panel_screw_x1"], P["panel_screw_x2"]
    return lid, end + [(x, P["floor_screw_z"]) for x in (x1, x2, X / 2, X - x2, X - x1)]


def cover_case():
    P = variants.params("cover")
    BZ, lw = P["board_z0"], P["ledge_w"]
    lid_s, end_s = cover_screws(P)
    # the tub
    t = box(W, X - W, YF, YN, FZ, W).fuse(box(W, X - W, YF, W, FZ, HI))
    for x0, x1 in ((-R, W), (X - W, X + R)):
        t = t.fuse(s.yz(x0, x1, side_section(YN)))
    t = one(t)
    t = fillet(t, [(W, W), (X - W, W)], 2, CR)
    ring = box(W, X - W, W, YN, W, BZ).cut(s.rring(P["board_x0"] + lw, P["board_x1"] - lw, P["board_y0"] + lw, YN + 4,
                                                   P["board_r"] - lw, W - 1, BZ + 1))
    for a in [ring, box(W, X - W, YN - P["end_rib_t"], YN, W, P["end_rib_z"])] + under(P, YN):
        t = t.fuse(a)
    t = t.removeSplitter()
    for c in j.FRONT:
        for k in slot(c, YF, W):
            t = t.cut(k)
    t = board_threads(t, P)
    for x, y, z in lid_s:
        t = t.cut(tap(j.D, (x, y, z - j.D), (0, 0, 1)))
    for x, z in end_s:
        t = t.cut(tap(j.D, (x, YN - j.D, z), (0, 1, 0)))
    g, cz = end_groove(P)
    go, gi = W - GL - GW, W - GL
    front = s.rring(go, X - go, go, 200, CR + GL + GW, HI - GD, HI + 1).cut(s.rring(gi, X - gi, gi, 190, CR + GL, 0, 100))
    g += [front.common(box(-R, X + R, YF, W + CR, 0, 100)), side_groove(P, go, gi, cz), side_groove(P, X - gi, X - go, cz)]
    for k in g:
        t = t.cut(k)
    # the cover
    hy0 = P["hood_y0"]
    c = box(-R, X + R, YF, YNO, SEAT, LOW).fuse(box(-R, X + R, YN, YNO, FZ, SEAT))
    c = c.fuse(box(-R, X + R, YF, A, SEAT, TOP)).fuse(box(HX0, HX1, hy0, YNO, SEAT, TOP))
    c = c.cut(box(-R - 1, X + R + 1, YF - 1, BY, SEAT - 1, HI)).cut(hood_inside(P, SEAT - 1))
    run, side = P["slope_side_run"], ((-R, 2 * W), (X - 2 * W, X + R))
    for x0, x1 in side:
        c = c.fuse(s.prism_yz([(A, SEAT), (A + run, SEAT), (A + run, LOW), (A, TOP)], x0, x1))
    for q in s.cones()[:2]:
        c = c.fuse(s.cone(*q))
    for x0, x1 in ((-R, W), (X - W, X + R)):                       # down to the seat under the band; the north knee
        c = c.fuse(box(x0, x1, A - s.KM, BY, SEAT, HI)).fuse(box(x0, x1, YN - KR, YN, SEAT - KR, SEAT))
    c = receptacles(c)
    g_, lt, z0 = P["lip_gap"], P["lip_t"], SEAT - P["lip_h"]
    lips = []
    for m in (0, 1):
        a = box(W + g_, W + g_ + lt, BY + 2 * W, YN - P["lip_stop"], z0, SEAT)
        a = a.makeChamfer(P["lip_chamfer"], [e for e in a.Edges if abs(e.BoundBox.XMax - W - g_) < 1e-6 and abs(e.BoundBox.ZMax - z0) < 1e-6])
        lips.append(a if m == 0 else a.mirror(V(X / 2, 0, 0), V(1, 0, 0)))
    for a in lips:
        c = c.fuse(a)
    c = one(c)
    walls = [s.yz(x0, x1, side_section(YN)) for x0, x1 in ((-R, W), (X - W, X + R))]
    for a in walls:
        c = c.cut(a)
    for q in j.BACK:
        for k in slot(q, YN, YNO, drop=P["t1s_drop"]):
            c = c.cut(k)
    d = P["clear_d"]
    for x, y, z in lid_s:
        c = c.cut(cyl(d, 60, (x, y, SEAT - 1 if z < HI else HI - 1), (0, 0, 1)))
    for x, z in end_s:                                             # slots: room for the last `ride` down
        r = P["ride"]
        k = cyl(d, 40, (x, YN - 1, z), (0, 1, 0)).fuse(cyl(d, 40, (x, YN - 1, z - r), (0, 1, 0)))
        c = c.cut(k.fuse(box(x - d / 2, x + d / 2, YN - 1, YN + 39, z - r, z)))
    return {"Tub": one(t), "Cover": one(c)}


# ---------------------------------------------------------------- option 2: tray and shell
def shell_screws(P):
    """(x, y, top height) of the screws down through the shell's walls into the tray."""
    out = [(x, y, TOP if z > SEAT + 1 else LOW) for x, y, z in j.LID_SCREWS if y < YN]
    ys = j.Y + R / 2
    out += [(x, ys, LOW) for x in (-R / 2, P["north_x1"], P["north_x2"], X - P["north_x2"], X - P["north_x1"], X + R / 2)]
    return out + [((HX0 + HX1) / 2, ys, TOP)]


def clamshell_case():
    P = variants.params("clamshell")
    BZ, lw, ZJ = P["board_z0"], P["ledge_w"], P["joint_z"]
    screws = shell_screws(P)
    pins = [(x, P["pin_y"]) for x in (-R / 2, X + R / 2)]
    t = box(-R, X + R, YF, YNO, FZ, ZJ).cut(s.rring(W, X - W, W, YN, CR, W, ZJ + 1))
    ring = s.rring(W, X - W, W, YN, CR, W, BZ).cut(s.rring(P["board_x0"] + lw, P["board_x1"] - lw, P["board_y0"] + lw,
                                                           P["board_y1"] - lw, P["board_r"] - lw, W - 1, BZ + 1))
    inside = s.rring(W, X - W, W, YN, CR, W, BZ)
    t = t.fuse(ring)
    for a in under(P, YN):
        t = t.fuse(a.common(inside))
    t = one(t)
    yl = P["board_y1"] - lw
    t = fillet(t, [(W + P["block_w"], yl), (X - W - P["block_w"], yl)], 2, P["block_r"], zmax=BZ + 0.01)
    t = board_threads(t, P)
    for x, y, _ in screws:
        t = t.cut(tap(j.D, (x, y, ZJ - j.D), (0, 0, 1)))
    for x, y in pins:
        t = t.cut(cyl(P["pin_d"], P["pin_h"], (x, y, ZJ - P["pin_h"]), (0, 0, 1)))
    go, gi = W - GL - GW, W - GL
    t = t.cut(s.rring(go, X - go, go, YN + GL + GW, CR + GL + GW, ZJ - GD, ZJ + 1).cut(s.rring(gi, X - gi, gi, YN + GL, CR + GL, 0, 100)))
    c = box(-R, X + R, YF, YNO, ZJ, LOW).fuse(box(-R, X + R, YF, A, ZJ, TOP)).fuse(box(HX0, HX1, P["hood_y0"], YNO, ZJ, TOP))
    c = c.cut(s.rring(W, X - W, W, YN, CR, ZJ - 1, SEAT))
    band = box(W, X - W, W, BY, ZJ - 1, HI)
    band = fillet(band, [(W, W), (X - W, W)], 2, CR)
    band = fillet(band, [(W, BY), (X - W, BY)], 2, P["inside_r"])
    c = c.cut(band).cut(hood_inside(P, ZJ - 1))
    c = receptacles(c)
    for q in j.FRONT:
        for k in slot(q, YF, W, to=ZJ):
            c = c.cut(k)
    for q in j.BACK:
        for k in slot(q, YN, YNO, to=ZJ):
            c = c.cut(k)
    for x, y, z in screws:
        c = c.cut(cyl(P["clear_d"], 60, (x, y, ZJ - 1), (0, 0, 1)))
    for x, y in pins:
        c = c.cut(cyl(P["pin_d"], P["pin_h"], (x, y, ZJ), (0, 0, 1)))
    return {"Tray": one(t), "Shell": one(c)}


CASES = {"cover": cover_case, "clamshell": clamshell_case}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name in os.environ.get("NODE60_CASE", "cover clamshell").split():
        for body, sh in CASES[name]().items():
            bb = sh.BoundBox
            print(f"REF {name} {body}: {sh.ShapeType} valid {sh.isValid()} solids {len(sh.Solids)} {sh.Volume / 1000:.1f} cm3 "
                  f"box {bb.XLength:.1f} x {bb.YLength:.1f} x {bb.ZLength:.1f}", flush=True)
            sh.exportStep(str(OUT / f"{body.lower()}.step"))


if __name__ in ("__main__", "reference"):
    if not os.environ.get("NODE60_REF_LIB"):
        main()
