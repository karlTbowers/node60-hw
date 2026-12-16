"""What seals each two-piece case, as solids to look at: the O-ring of 1, 2 and 5, the silicone of 3 and 4. For the site's 3D
pages (../export_web.py); used inside FreeCAD. Shapes only: the O-ring is drawn filling its groove, the bead as laid (2.2 x
2.5 mm), each ring as it stands once the case is closed."""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
os.environ["NODE60_REF_LIB"] = os.environ["NODE60_LIQ_LIB"] = os.environ["NODE60_WO_LIB"] = "1"
sys.path.insert(0, str(HERE))
import liquid as L  # noqa: E402
import reference as r  # noqa: E402
import variants  # noqa: E402
import wedge_oring as wo  # noqa: E402

box, s, j = L.box, L.s, L.j
X, W, R, YN, YF, YNO, HI = L.X, L.W, L.R, L.YN, L.YF, L.YNO, L.HI
BEAD = 2.2


def join(parts):
    q = parts[0]
    for k in parts[1:]:
        q = q.fuse(k)
    return q.removeSplitter()


def cover(_):
    """The O-ring of 1: reference.py's cuts for the tub's groove, only as far up as the tub's own walls."""
    P = variants.params("cover")
    parts, cz = r.end_groove(P)
    go, gi, gd = W - r.GL - r.GW, W - r.GL, r.GD
    ring = s.rring(go, X - go, go, 200, r.CR + r.GL + r.GW, HI - gd, HI + 1).cut(s.rring(gi, X - gi, gi, 190, r.CR + r.GL, 0, 100))
    parts += [ring.common(box(-R, X + R, YF, W + r.CR, 0, 100)), r.side_groove(P, go, gi, cz), r.side_groove(P, X - gi, X - go, cz)]
    return {"seal": [join(parts).common(s.yz(-R, X + R, r.side_section(YN)))]}


def clamshell(_):
    z, go, gi = variants.params("clamshell")["joint_z"], W - r.GL - r.GW, W - r.GL
    return {"seal": [s.rring(go, X - go, go, YN + r.GL + r.GW, r.CR + r.GL + r.GW, z - r.GD, z).cut(
        s.rring(gi, X - gi, gi, YN + r.GL, r.CR + r.GL, 0, 100))]}


def wedge(_):
    """One bead: round the sloping top, down the tub's north face, over the side blocks and along the floor's rib."""
    P, zr = L.PW, L.zr

    def top(x0, x1, y0, y1):
        return s.prism_yz([(y0, zr(y0)), (y1, zr(y1)), (y1, zr(y1) + BEAD), (y0, zr(y0) + BEAD)], x0, x1)

    def end(x0, x1, z0, z1):
        return box(x0, x1, YN, YN + BEAD, z0, z1)
    xb, a, b = W + P["block_w"], -1.6, .9
    out = [top(a, b, a, YN), top(X - b, X - a, a, YN), top(a, X - a, a, b), end(xb - 4, X - xb + 4, 1.5, 4.0)]
    for x0, x1, z0, z1 in ((a, b, 4.6, zr(YN)), (a, xb - 1.5, 4.6, 7.1), (xb - 4, xb - 1.5, 1.5, 7.1)):
        out += [end(x0, x1, z0, z1), end(X - x1, X - x0, z0, z1)]
    return {"seal": [join(out)]}


def sealed(_):
    """The bead, turned outward either side of each cutout to meet that connector's ring, and the eight rings."""
    P = L.PS
    z, back = P["joint_z"], P["seal_back"]
    yf, yn, ff, fn = W - back - 2, YN + back + 2, YF + P["moat_d"], YNO - P["moat_d_t1s"]

    def run(x0, x1, y0, y1):
        return box(x0, x1, y0, y1, z, z + BEAD)
    out = [run(-1.6, .9, yf - BEAD, yn + BEAD), run(X - .9, X + 1.6, yf - BEAD, yn + BEAD)]
    for cs, y0, y1, u0, u1, e in ((j.FRONT, yf - BEAD, yf, ff, yf, 11.0), (j.BACK, yn, yn + BEAD, yn, fn, 10.0)):
        xs = sorted(c["x"] for c in cs)
        ends = [-1.6] + [v for x in xs for v in (x - e, x + e)] + [X + 1.6]
        out += [run(a, b, y0, y1) for a, b in zip(ends[::2], ends[1::2])]
        for x in xs:
            out += [run(x - e - BEAD, x - e, u0, u1), run(x + e, x + e + BEAD, u0, u1)]
    rings = []
    for k, c in zip(L.moats(), list(j.FRONT) + list(j.BACK)):
        y0, y1 = (YF, ff) if c in j.FRONT else (fn, fn + 3)              # the T1S rings stop 3.6 mm short of the face
        m = k.common(box(-50, 300, y0, y1, -50, 90))
        for h in r.slot(c, y0 - 1, y1 + 1, to=z)[:2]:
            m = m.cut(h)
        rings.append(m)
    return {"seal": [join(out)], "rings": rings}


def wedge_oring(_):
    """The O-ring of 5: wedge_oring.py's cuts for the tub's groove, only as far up as the tub's own top."""
    return {"seal": [join(wo.groove()).common(s.yz(-R, X + R, wo.section(YF)))]}


CASES = {"wedge_oring": wedge_oring, "cover": cover, "clamshell": clamshell, "wedge": wedge, "sealed": sealed}
