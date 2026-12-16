"""A two-piece case's Fusion bodies against reference.py's solids, built on their own. Run with freecadcmd:

    NODE60_CASE=cover|clamshell|wedge|sealed|wedge_oring freecadcmd mechanical/two-piece/compare.py

Reads build/two-piece/<case>/ and build/two-piece/reference/ (liquid.py's solids, in liquid/, for wedge and sealed). Two things are Fusion's alone, the reference leaves them
sharp: the rounds on the lid's outside and the 0.5 mm chamfers on the case's outside edges. So every piece of
difference must lie on the closed case's outside, within a round's reach of an edge that has one, or a chamfer's of
any other; nothing may differ at a joint, in the cavity, at a cutout, a thread, a groove or a seat. The cover's two
quarter cones are compared point by point (OCC's booleans fail between two copies of one cone). The wedge has two more
places, each named with its volume: the cover's radius in the corner of plane and north wall (EndFillet), and the
broken inside edge round the cavity's two front corners, where the reference has none."""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import FreeCAD as App  # noqa: E402
import Part  # noqa: E402
import variants  # noqa: E402

V, CASE = App.Vector, os.environ.get("NODE60_CASE", "cover")
P = variants.params(CASE)
B = HERE.parent / "build" / "two-piece"
X, W, R, A = P["outside_x"], P["wall"], P["rim"], P["front_y1"]
XL, XH = -R, X + R
YL, YH = W - P["front_wall_t"], P["outside_y"] - W + P["north_wall_t"]
WEDGE = CASE == "wedge"
TOP, LOW, FZ = P["front_z"], P["low_z"], W - P["floor_t"]
h0, h1, hy, run, hip = P["hood_x0"], P["hood_x1"], P["hood_y0"], P["slope_side_run"], P["hip_run"]
seg = lambda a, b: Part.LineSegment(V(*a), V(*b)).toShape()       # noqa: E731
# the edges with a round: (segment, reach)
r4, r7 = P["top_round_r"], P["lid_knee_r"]
rounds = [(seg((XL, A, TOP), (XH, A, TOP)), r4), (seg((XL, A, LOW), (XH, A, LOW)), r4)]
for x in (h0, h1):
    rounds += [(seg((x, hy, z), (x, YH, z)), r4) for z in (TOP, LOW)] + [(seg((x, hy, LOW), (x, hy, TOP)), r4)]
rounds += [(seg((h0, hy, z), (h1, hy, z)), r4) for z in (TOP, LOW)]
cones = []
if CASE == "cover":
    for a, b, s in ((XL, 2 * W, 1), (XH, X - 2 * W, -1)):
        rounds += [(seg((a, A, TOP), (b, A, TOP)), r7), (seg((a, A + run, LOW), (b, A + run, LOW)), r7),
                   (seg((b, A, TOP), (b + s * hip, A, LOW)), r4)]
        e = Part.Ellipse(V(b, A + run, LOW), V(b + s * hip, A, LOW), V(b, A, LOW)).toShape()           # the cone's foot
        rounds.append((e, r7))
        x0, x1 = sorted((b, b + s * (hip + 0.5)))
        cones.append(Part.makeBox(x1 - x0, run + 1, TOP - LOW + 1, V(x0, A - 0.5, LOW - 0.5)))
CH = P["outer_chamfer"]
# where three or more rounded edges meet Fusion blends the corner with set-backs along each: twice the reach there
corners = [(V(x, hy, z), 2 * r4) for x in (h0, h1) for z in (TOP, LOW)]
if CASE == "cover":
    for b, s in ((2 * W, 1), (X - 2 * W, -1)):
        corners += [(V(b, A, TOP), 2 * r7), (V(b + s * hip, A, LOW), 2 * r7)]


def outside(p):
    """How far the point is from the closed case's outside, at most (0 on it): its box, its two levels and their sides."""
    d = [abs(p.x - XL), abs(p.x - XH), abs(p.y - YL), abs(p.y - YH), abs(p.z - FZ), abs(p.z - TOP), abs(p.z - LOW),
         abs(p.x - h0), abs(p.x - h1), abs(p.y - A)]
    if CASE == "cover":                                        # the sloped blocks' tops (45 degrees)
        d.append(abs((p.y - A) * (TOP - LOW) + (p.z - TOP) * run) / (run * run + (TOP - LOW) ** 2) ** 0.5)
    if CASE == "wedge_oring":                                  # the side rails' tops and inner sides
        q, t1, t2, yb, zb = P["rail_t"], P["wedge_t"], P["wedge_t2"], P["bend_y"], P["bend_z"] + P["rail_t"]
        level = P["wedge_z"] - (P["rail_y0"] - W) * t1 + q
        k = (level - zb) / (yb - P["rail_y1"])
        d += [abs(p.z - P["wedge_z"] + (p.y - W) * t1 - q) / P["wedge_n"], abs(p.z - level), abs(p.z - zb - k * (yb - p.y)) / (1 + k * k) ** 0.5,
              abs(p.z - zb + (p.y - yb) * t2) / P["wedge_n2"], abs(p.x - 2 * W), abs(p.x - X + 2 * W)]
    if WEDGE:                                                  # the side rails' tops and inner sides, the front step
        t, q, zr = P["wedge_t"], P["rail_t"], lambda y: P["wedge_z"] - (y - W) * P["wedge_t"]       # noqa: E731
        n, y0, y1, y2 = P["wedge_n"], P["rail_y0"], P["rail_y1"], P["rail_y2"]
        k = (zr(y0) - zr(y2)) / (y2 - y1)
        d += [abs(p.z - zr(p.y) - q) / n, abs(p.z - zr(y0) - q), abs(p.z - zr(y2) - q - k * (y2 - p.y)) / (1 + k * k) ** 0.5,
              abs(p.x - 2 * W), abs(p.x - X + 2 * W)]
    return sorted(d)


def named(p):
    """The wedge cover's radius, which the reference leaves out (its broken front corners: see below)."""
    if not WEDGE:
        return None
    yn = P["outside_y"] - W
    zn = P["wedge_z"] - (yn - W) * P["wedge_t"]
    if abs(p.y - yn) <= P["end_fillet"] and abs(p.z - zn) <= P["end_fillet"] and (p.x < W + P["inside_r"] + 0.1 or p.x > X - W - P["inside_r"] - 0.1):
        return "the cover's radius at its north corner"
    return None


def samples(s):
    out = [v.Point for v in s.Vertexes]
    for f in s.Faces:
        u0, u1, v0, v1 = f.ParameterRange
        for i in range(1, 5):
            for k in range(1, 5):
                u, v = u0 + (u1 - u0) * i / 5, v0 + (v1 - v0) * k / 5
                if f.isPartOfDomain(u, v):
                    out.append(f.valueAt(u, v))
    return out


bad = 0
for name in variants.BODIES[CASE]:
    ref = B / "reference" / f"{name.lower()}.step" if CASE in ("cover", "clamshell") else \
        B / ("reference" if CASE == "wedge_oring" else "liquid") / f"{CASE}-{name.lower()}.step"
    m, r = (Part.read(str(q)).Solids[0] for q in (B / CASE / f"{name.lower()}.step", ref))
    whole = (m, r)
    for c in cones if name == "Cover" else []:
        m, r = m.cut(c), r.cut(c)
    for fuzz in (1e-4, 1e-3, 1e-5, 2e-3, 5e-3):                # a failed boolean gives the whole body back: the two must add up
        extra, missing = m.cut([r], fuzz), r.cut([m], fuzz)
        if abs(m.Volume - r.Volume - extra.Volume + missing.Volume) < 1:
            break
    else:
        print(f"DIFF {name}: no boolean added up")
        bad += 1
    worst, n = 0.0, 0
    if WEDGE and name == "Tub":                                # the reference does not break the edge round the two corners
        k = W + P["cavity_r"] + 0.05
        both = [Part.makeBox(k, k, 4, V(x, 0, P["wedge_z"] - 3)) for x in (0, X - k)]
        print(f"COMPARE {name}: the broken edge round the front corners, {sum(missing.common(q).Volume for q in both):.2f} mm3 missing, "
              f"{sum(extra.common(q).Volume for q in both):.2f} extra")
        for q in both:
            extra, missing = extra.cut(q), missing.cut(q)
    for what, d in (("extra", extra), ("missing", missing)):
        for s in d.Solids:
            if s.Volume < 1e-3:
                continue
            far, pts = 0.0, samples(s)
            what2 = {named(p) for p in pts}
            if len(what2) == 1 and None not in what2:
                print(f"COMPARE {name}: {s.Volume:.2f} mm3 {what}, {what2.pop()}")
                continue
            for p in pts:
                q = Part.Vertex(p)
                # inside a round's reach (twice at corners where rounds meet), or within a chamfer's leg of two outside faces
                if any(q.distToShape(e)[0] <= k + 0.3 for e, k in rounds) or outside(p)[1] <= CH + 0.02 \
                        or any((p - c).Length <= k for c, k in corners):
                    continue
                d_ = min(q.distToShape(e)[0] - k for e, k in rounds)
                if d_ > far:
                    far, where = d_, p
            if far > 0:
                n += 1
                b = s.BoundBox
                print(f"DIFF {name} {what} {s.Volume:.3f} mm3 at x {b.XMin:.2f}..{b.XMax:.2f} y {b.YMin:.2f}..{b.YMax:.2f} z {b.ZMin:.2f}..{b.ZMax:.2f}, "
                      f"{far:.2f} mm past a round at ({where.x:.2f}, {where.y:.2f}, {where.z:.2f})")
    if name == "Cover":                                        # the cones: points on one lid's surface lie on the other's
        off = 0
        for a, b in (whole, whole[::-1]):
            for c in cones:
                for f in a.common(c).Faces:
                    for p in samples(Part.Shell([f])):
                        if not c.isInside(p, -1e-3, False) or any(Part.Vertex(p).distToShape(e)[0] <= k + 0.3 for e, k in rounds):
                            continue
                        off = max(off, Part.Vertex(p).distToShape(Part.Shell(b.Faces))[0])
        print(f"COMPARE {name}: the cones' surfaces agree to {off:.4f} mm beyond the rounds")
        n += off > 0.01
    bad += n
    print(f"COMPARE {name}: {extra.Volume:.1f} mm3 extra, {missing.Volume:.1f} mm3 missing, {n} piece(s) beyond the outside rounds and chamfers")
print(f"compare {CASE}: " + ("ok" if not bad else "DIFFERS"))
