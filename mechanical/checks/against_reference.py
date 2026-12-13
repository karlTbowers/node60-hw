"""Each exported body against the same piece built another way, from boxes, cylinders and prisms.

Run with freecadcmd (FreeCAD is used here only as a geometry kernel to read STEP; the model is Fusion's):

    NODE60_STEP_DIR=mechanical/build freecadcmd mechanical/checks/against_reference.py

Reads {tub,northpanel,lid}.step from NODE60_STEP_DIR and compares each with joint-study/seal.py's slope()
solids, built from the placement scripts directly. No volume may be unshared (0.01 mm3 allowed for round-off; the booleans are fuzzy, to 1e-5 mm first).
One exception, the lid's outside rounds (top_round_r, 2026-12-12): Fusion fillets the reference leaves sharp, since
FreeCAD's fillets cannot follow Fusion's corner blends. There every piece of difference must lie within the radius
(+0.3 mm) of the rounded edges, found on the reference by seal.lid_round_points() and the edges running on from them
without a kink, or within twice that of a corner where three or more of them meet; what lies elsewhere must be under
1 mm3 in all and thinner than 0.01 mm (slivers where Fusion's blended faces meet flat ones: 0.34 mm3, 2.8 um, on
2026-12-12).
The lid's four quarter cones (2026-12-12): OCC's booleans fail between two copies of the same cone (Fusion's and the
reference's, nearly coincident surfaces meeting at a point), and take the whole lid with them. So the lid is compared
in two parts: outside a box over each cone's footprint as above, and inside each box on its own, where a looser
tolerance (0.01 mm) is tried last. The pieces of difference from both go to the round-zone test together.
The case's outer chamfers (outer_chamfer, 2026-12-12) are in the model and not in the reference: chamfer_zone() finds
the edges on the reference by the model's own rule (sharp, convex, both faces outside the closed case by rays from a
7 x 7 grid on each) and every body's difference must lie within the chamfer's leg (+0.3 mm) of them, as for the rounds.
Prints one line per body and, for a body that differs, where: the bounding box of each piece of difference.
The last line is "reference: ok" or "reference: DIFFERS".
"""
import os
import sys
from pathlib import Path

import Part

MECH = Path(__file__).resolve().parent.parent
STEPS = Path(os.environ.get("NODE60_STEP_DIR", MECH / "build"))
os.environ["NODE60_JOINT_LIB"] = os.environ["NODE60_SEAL_LIB"] = "1"
sys.path.insert(0, str(MECH / "joint-study"))
import seal  # noqa: E402

ref = seal.slope()[0]
V = __import__("FreeCAD").Vector


def round_zone(body):
    """The lid's rounded edges on the reference (which leaves them sharp): the edges through seal's points and the
    edges that run on from them without a kink (as Fusion's tangent chains), each with its radius."""
    def through(p):
        best = min(body.Edges, key=lambda e: e.distToShape(Part.Vertex(V(*p)))[0])
        assert best.distToShape(Part.Vertex(V(*p)))[0] < 0.02, f"no reference edge through {p}"
        return best
    def tangent(e, v):                              # None where it has none (an edge ending in a cone's apex)
        try:
            t = e.tangentAt(e.FirstParameter if (e.Vertexes[0].Point - v.Point).Length < 1e-6 else e.LastParameter)
        except Exception:                           # FreeCAD raises its own error type here
            return None
        return t.normalize() if t.Length > 1e-12 else None
    chosen = []                                     # (edge, radius)
    for radius, pts in seal.lid_round_points():
        todo = [through(p) for p in pts]
        while todo:
            e = todo.pop()
            if any(e.isSame(c) for c, _ in chosen):
                continue
            chosen.append((e, radius))
            for v in e.Vertexes:
                for f in body.Edges:
                    if f.isSame(e) or not any((w.Point - v.Point).Length < 1e-6 for w in f.Vertexes):
                        continue
                    te, tf = tangent(e, v), tangent(f, v)
                    if te is not None and tf is not None and abs(te.dot(tf)) > 0.999:
                        todo.append(f)
    return chosen


def samples(solid, n=6):
    """Points of a solid: its vertices and a grid on each face."""
    out = [v.Point for v in solid.Vertexes]
    for f in solid.Faces:
        u0, u1, v0, v1 = f.ParameterRange
        for i in range(n + 1):
            for k in range(n + 1):
                q = f.valueAt(u0 + (u1 - u0) * i / n, v0 + (v1 - v0) * k / n)
                if f.isInside(q, 1e-6, True):
                    out.append(q)
    return out
FUZZ = (1e-5, 1e-4, 1e-3)       # mm
CONE_FUZZ = FUZZ + (1e-2,)


def differ(sh, r, fuzz_list):
    """(extra, missing, fuzz): sh's volume outside r and r's outside sh, by the first tolerance at which neither cut
    failed (a failed cut hands back its input, or most of it). None when every one failed."""
    for fuzz in fuzz_list:
        extra, missing = sh.cut(r, fuzz), r.cut(sh, fuzz)
        if extra.Volume < 0.5 * sh.Volume and missing.Volume < 0.5 * r.Volume:
            return extra, missing, fuzz
    return None


def cone_boxes():
    """A box over each of the lid's quarter cones, from the low lid's top to above the band's."""
    import joint as j
    out = []
    for cx, cy, su, sv, ru, rv in seal.cones():
        out.append(j.box(min(cx, cx + su * ru), max(cx, cx + su * ru), min(cy, cy + sv * rv), max(cy, cy + sv * rv),
                         seal.LOW - 0.5, seal.TOP + 0.5))
    return out


def cone_surfaces(in_boxes, zone, n=6, tol=0.01):
    """In each cone's box, every point sampled on one lid's surface that lies beyond the reach of the rounded edges
    must lie on the other lid's surface (to tol, the boolean's loosest tolerance there). The volume test alone is
    blind to a cone's shape where the corner blends' allowance covers nearly all of it (the hood's, 11.8 mm across,
    under a 14.6 mm ball at its apex). Returns the number of points off; prints the worst."""
    off, worst = 0, (0.0, None)
    for box, a_, c_ in in_boxes:
        bb = box.BoundBox
        planes = [(0, bb.XMin), (0, bb.XMax), (1, bb.YMin), (1, bb.YMax), (2, bb.ZMin), (2, bb.ZMax)]
        for mine, other in ((a_, c_), (c_, a_)):
            target = Part.makeCompound([f for f in other.Faces
                                        if not any(abs(f.BoundBox.getPoint(0)[k] - v) < 1e-6 and abs(f.BoundBox.getPoint(6)[k] - v) < 1e-6
                                                   for k, v in planes)])
            for f in mine.Faces:
                fb = f.BoundBox
                if any(abs((fb.XMin, fb.YMin, fb.ZMin)[k] - v) < 1e-6 and abs((fb.XMax, fb.YMax, fb.ZMax)[k] - v) < 1e-6
                       for k, v in planes):
                    continue                          # the box's own face, where the common cut the lid
                for q in samples(f, n):
                    v_ = Part.Vertex(q)
                    if any(e.distToShape(v_)[0] <= radius + 0.3 for e, radius in zone):
                        continue
                    d = target.distToShape(v_)[0]
                    if d > tol:
                        off += 1
                        if d > worst[0]:
                            worst = (d, q)
    if off:
        q = worst[1]
        print(f"  beyond the rounds in the cones' boxes: {off} points off the other surface, the worst {worst[0]:.3f} mm "
              f"at x {q.x:.2f}, y {q.y:.2f}, z {q.z:.2f}")
    else:
        print("  in the cones' boxes, every point beyond the rounds lies on both surfaces")
    return off


def chamfer_zone(name):
    """The reference's edges the model chamfers (params' outer_chamfer, 2026-12-12), found by the model's rule on the
    reference itself: sharp, convex, and both faces outside the closed case (a ray along the face's outward normal
    meets none of the three bodies). Each with the chamfer's leg as its radius for the zone test."""
    leg = seal.j.J["outer_chamfer"]
    body = ref[name]
    others = list(ref.values())
    seen = {}

    def normal(face, q):
        u, v = face.Surface.parameter(q)
        n = face.normalAt(u, v)
        if body.isInside(q + n * 0.02, 1e-7, False):              # faces of a solid point out; make sure
            n = n * -1
        return n

    def outside(face):                                            # every point of a grid on it, as the model
        key = face.hashCode()
        if key not in seen:
            u0, u1, v0, v1 = face.ParameterRange
            grid = (0.07, 0.21, 0.36, 0.5, 0.64, 0.79, 0.93)     # a 7 x 7 grid, as model.py's GRID
            pts = [face.valueAt(u0 + (u1 - u0) * i, v0 + (v1 - v0) * k) for i in grid for k in grid]
            pts = [q for q in pts if face.isInside(q, 1e-6, True)]
            clear = bool(pts)
            for q in pts:
                n = normal(face, q)
                ray = Part.LineSegment(q + n * 0.02, q + n * 600).toShape()
                if any(ray.distToShape(b_)[0] < 1e-6 for b_ in others):
                    clear = False
                    break
            seen[key] = clear
        return seen[key]

    out = []
    for e in body.Edges:
        fs = body.ancestorsOfType(e, Part.Face)
        if len(fs) != 2 or fs[0].isSame(fs[1]):
            continue
        if not (outside(fs[0]) and outside(fs[1])):
            continue
        q = e.valueAt((e.FirstParameter + e.LastParameter) / 2)
        n1, n2 = normal(fs[0], q), normal(fs[1], q)
        if n1.dot(n2) > 0.9:
            continue
        m = n1 + n2
        if m.Length < 1e-9 or body.isInside(q + m.normalize() * 0.005, 1e-7, True):
            continue                                              # concave
        out.append((e, leg))
    print(f"  {name.lower()}: {len(out)} reference edges chamfered by the model's rule")
    return out


bad = []
for name, r in ref.items():
    sh = Part.read(str(STEPS / f"{name.lower()}.step"))
    in_boxes = []
    # A fuzzy boolean: Fusion's and the reference's faces coincide to about 1e-7 mm, and an exact boolean on
    # nearly coincident faces can fail and hand back its input unchanged. A failed cut is caught by differ().
    if name == "Lid":                               # apart from its cones (see the docstring)
        boxes = cone_boxes()
        tool = boxes[0].multiFuse(boxes[1:])
        in_boxes = [(b_, sh.common(b_), r.common(b_)) for b_ in boxes]
        parts = [differ(sh.cut(tool), r.cut(tool), FUZZ)] + [differ(a_, c_, CONE_FUZZ) for _, a_, c_ in in_boxes]
        if any(p_ is None for p_ in parts):
            print(f"{name.lower()}: PROBLEM the boolean against the reference failed at every tolerance tried, in part "
                  + ", ".join(w for w, p_ in zip(("outside the cones", "cone 1", "cone 2", "cone 3", "cone 4"), parts) if p_ is None))
            bad.append(name)
            continue
        extra = Part.makeCompound([s_ for p_ in parts for s_ in p_[0].Solids])
        missing = Part.makeCompound([s_ for p_ in parts for s_ in p_[1].Solids])
        if max(p_[2] for p_ in parts) > FUZZ[-1]:
            print(f"  (inside the cones' boxes compared at up to {max(p_[2] for p_ in parts)} mm)")
    else:
        got = differ(sh, r, FUZZ)
        if got is None:
            print(f"{name.lower()}: PROBLEM the boolean against the reference failed at every tolerance tried {FUZZ}")
            bad.append(name)
            continue
        extra, missing, _ = got
    print(f"{name.lower()}: against the reference solid: {extra.Volume:.6f} mm3 extra, {missing.Volume:.6f} mm3 missing")
    if extra.Volume + missing.Volume > 0.01:
        # The lid's raised edges are Fusion fillets the reference leaves sharp: every piece of difference must lie
        # within the radius of those edges (a constant-radius round takes or adds nothing farther from its edge).
        zone = (round_zone(r) if name == "Lid" else []) + chamfer_zone(name)
        tubes, ends = [], {}                         # everything within each edge's radius (+0.3 mm: the chords
        for e, radius in zone:                       # of the curved edges' tubes sag up to that) of the rounded edges
            reach = radius + 0.3
            straight = e.Curve.TypeId == "Part::GeomLine"
            pts = [e.Vertexes[0].Point, e.Vertexes[-1].Point] if straight else e.discretize(Distance=3.0)
            for a_, b_ in zip(pts, pts[1:]):
                if (b_ - a_).Length > 1e-6:
                    tubes.append(Part.makeCylinder(reach, (b_ - a_).Length, a_, b_ - a_))
            tubes += [Part.makeSphere(reach, q) for q in pts]
            for v in e.Vertexes:
                key = tuple(round(c, 4) for c in v.Point)
                n, rr = ends.get(key, (0, 0.0))
                ends[key] = (n + 1, max(rr, reach))
        # Where three or more rounded edges meet, Fusion blends the corner with set-backs along each edge: allow
        # twice the reach round those corners.
        corners = [(V(*k), rr) for k, (n, rr) in ends.items() if n >= 3]
        balls = [Part.makeSphere(2 * rr, q) for q, rr in corners]
        tool = tubes[0].multiFuse(tubes[1:])
        tool2 = balls[0].multiFuse(balls[1:]) if balls else None
        if tool2 is not None and tool2.isNull():
            tool2 = Part.makeCompound(balls)
        def outside_of(d, t):                        # an empty result comes back as a null shape
            if d.isNull() or not d.Solids:
                return Part.makeCompound([])
            try:
                out_ = d.cut(t)
            except Exception:                        # a failed cut: the point-by-point stage below judges d whole
                return d
            return Part.makeCompound([]) if out_.isNull() else out_
        left = [(what, outside_of(d, tool)) for what, d in (("extra", extra), ("missing", missing))]
        if tool2 is not None:
            left = [(what, outside_of(l_, tool2)) for what, l_ in left]
        # The cut by the tubes can fail on a piece and hand it back whole (one of the cones' feet did on 2026-12-12).
        # So a piece left over is measured point by point too: if every point sampled on it lies within its edge's
        # reach of a rounded edge, or within twice that of a blended corner, it is the rounds' after all.
        def within(q):
            v_ = Part.Vertex(q)
            return (any(e.distToShape(v_)[0] <= radius + 0.3 + 1e-3 for e, radius in zone)
                    or any((q - c_).Length <= 2 * rr for c_, rr in corners))
        measured = 0
        for k_, (what, l_) in enumerate(left):
            keep_ = []
            for s_ in l_.Solids:
                if all(within(q) for q in samples(s_, 8)):
                    measured += 1
                else:
                    keep_.append(s_)
            left[k_] = (what, Part.makeCompound(keep_))
        if measured:
            print(f"  the cut by the rounds' tubes left {measured} piece(s) whole: within the rounds, point by point")
        outside = sum(l_.Volume for _, l_ in left)
        thick = 0.0                                  # the thickest leftover piece, on average over its largest extent
        for _, l_ in left:
            for s_ in l_.Solids:
                b = s_.BoundBox
                area = max(b.XLength * b.YLength, b.YLength * b.ZLength, b.XLength * b.ZLength)
                thick = max(thick, s_.Volume / area if area > 1e-9 else 0.0)
        print(f"  the difference is the rounds on {len(zone)} edges ({', '.join(f'{r_:g}' for r_ in sorted({r_ for _, r_ in zone}))} mm) and their {len(corners)} "
              f"corner blends: {outside:.4f} mm3 lies elsewhere, in pieces {thick * 1000:.1f} um thick on average at most")
        off = cone_surfaces(in_boxes, zone) if name == "Lid" and in_boxes else 0
        if outside < 1.0 and thick < 0.01 and not off:   # slivers where Fusion's blended faces meet flat ones
            continue
        for what, l_ in left:
            for s_ in l_.Solids:
                if s_.Volume > 0.01:
                    b = s_.BoundBox
                    print(f"  beyond the rounds: {what} {s_.Volume:.3f} mm3 at x {b.XMin:.2f} to {b.XMax:.2f}, "
                          f"y {b.YMin:.2f} to {b.YMax:.2f}, z {b.ZMin:.2f} to {b.ZMax:.2f}")
    if extra.Volume + missing.Volume > 0.01:
        bad.append(name)
        for what, d in (("extra", extra), ("missing", missing)):
            for s in d.Solids:
                if s.Volume > 1e-3:
                    b = s.BoundBox
                    print(f"  {what} {s.Volume:.3f} mm3 at x {b.XMin:.2f} to {b.XMax:.2f}, y {b.YMin:.2f} to {b.YMax:.2f}, "
                          f"z {b.ZMin:.2f} to {b.ZMax:.2f}")
print("reference: DIFFERS " + ", ".join(bad) if bad else "reference: ok")
