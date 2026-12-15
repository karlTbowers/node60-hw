"""Dimensioned drawings of the case, from the Fusion model's STEP exports (user, 2026-12-10: the CAD model is the
source of Node60's dimensions for everything; 2026-12-11: that model is in Fusion, not FreeCAD). FreeCAD's
TechDraw is only the drawing engine here; it reads the STEP files and nothing else.

    python3 mechanical/build.py                      # the model's STEP exports, checked against their references
    freecadcmd mechanical/drawing.py                 # -> docs/src/drawings/case/*.svg and case-dimensions.json

Every line is a projection or a section of the exported bodies (TechDraw.projectEx and Shape.slice), and
every dimension is measured on those bodies: overall size from their bounding boxes, wall thicknesses from
the sections, cutout and receptacle positions from the circles of their screw holes. Nothing is copied from
the placement scripts or the parameter sheet, so a drawing cannot disagree with the model. The tapped holes'
threads are not in a STEP file: build.py writes them from the design's hole features to build/holes.json, and
the thread callouts and the thin three-quarter circles at each thread's nominal size come from there.

Third-angle views, millimetres. Dimensions are measured from the case's outside front-left-bottom corner,
as seen from outside on each face. The docs build has no FreeCAD, so the SVGs are committed: run this
again after the model changes.
"""
import datetime
import json
import math
import os
from pathlib import Path

import FreeCAD as App
import Part
import TechDraw

HERE = Path(__file__).resolve().parent if "__file__" in globals() else Path("mechanical").resolve()
ROOT = HERE.parent
BUILD = HERE / "build"
OUT = ROOT / "docs" / "src" / "drawings" / "case"
V = App.Vector

pieces = {n: Part.read(str(BUILD / f"{n}.step")) for n in ("tub", "northpanel", "lid")}
HOLES = json.loads((BUILD / "holes.json").read_text())     # the design's tapped holes (2026-12-13), from Fusion
case = Part.makeCompound(list(pieces.values()))
BB = case.BoundBox
X0, Y0, Z0 = BB.XMin, BB.YMin, BB.ZMin                     # the outside front-left-bottom corner
f = lambda v: f"{v:.2f}".rstrip("0").rstrip(".")


# ---------------------------------------------------------------- views
# Each view: the model turned so the viewer looks down -w, with u to the right and v up, as seen from outside.
VIEWS = {
    "top":   ((1, 0, 0), (0, 1, 0), (0, 0, 1), "TOP, seen from above (front at the bottom)"),
    "front": ((1, 0, 0), (0, 0, 1), (0, -1, 0), "FRONT, seen from the south (output connectors)"),
    "back":  ((-1, 0, 0), (0, 0, 1), (0, 1, 0), "NORTH PANEL, seen from the north (T1S connectors)"),
    "right": ((0, 1, 0), (0, 0, 1), (1, 0, 0), "RIGHT SIDE, seen from the east (front on the left)"),
}


def turn(shape, u, v, w):
    m = App.Matrix(*u, 0, *v, 0, *w, 0, 0, 0, 0, 1)
    return shape.transformed(m)


def project(shape, view):
    u, v, w, _ = VIEWS[view]
    r = TechDraw.projectEx(turn(shape, u, v, w), V(0, 0, 1))
    visible = [e for k in (0, 1, 3) for e in r[k].Edges]          # sharp, smooth, outline
    hidden = [e for k in (5, 6, 8) for e in r[k].Edges]
    return visible, hidden


def uv(view, p):
    """A model point's (u, v) in a view, measured from the view's own lower-left outside corner."""
    u, v, w, _ = VIEWS[view]
    pu = u[0] * p.x + u[1] * p.y + u[2] * p.z
    pv = v[0] * p.x + v[1] * p.y + v[2] * p.z
    lo = turn(case, u, v, w).BoundBox
    return pu - lo.XMin, pv - lo.YMin


# ---------------------------------------------------------------- SVG
class Sheet:
    """One drawing, in millimetres. (u, v) are model millimetres from the view's lower-left corner."""

    def __init__(self, w, h, scale, margin=(30, 40, 30, 18)):
        self.s, self.ml, self.mt, self.mr, self.mb = scale, *margin
        self.w, self.h = w, h
        self.items = []

    def p(self, u, v):
        return self.ml + u * self.s, self.mt + (self.h - v) * self.s

    def path(self, edges, cls, lo):
        d = []
        for e in edges:
            pts = e.discretize(Deflection=0.05) if e.Curve.TypeId != "Part::GeomLine" else [e.Vertexes[0].Point, e.Vertexes[-1].Point]
            q = [self.p(pt.x - lo.XMin, pt.y - lo.YMin) for pt in pts]
            d.append("M" + " L".join(f"{x:.2f},{y:.2f}" for x, y in q))
        if d:
            self.items.append(f'<path class="{cls}" d="{" ".join(d)}"/>')

    def poly(self, pts, cls):
        q = [self.p(*pt) for pt in pts]
        self.items.append(f'<path class="{cls}" d="M{" L".join(f"{x:.2f},{y:.2f}" for x, y in q)} Z"/>')

    def text(self, x, y, s, cls="t", anchor="middle", rot=0):
        tr = f' transform="rotate({rot} {x:.2f} {y:.2f})"' if rot else ""
        self.items.append(f'<text class="{cls}" x="{x:.2f}" y="{y:.2f}" text-anchor="{anchor}"{tr}>{s}</text>')

    def arrow(self, x, y, dx, dy):
        n = math.hypot(dx, dy) or 1
        dx, dy = dx / n, dy / n
        a, b = 2.2, 0.7
        self.items.append(f'<path class="a" d="M{x:.2f},{y:.2f} L{x - a * dx - b * dy:.2f},{y - a * dy + b * dx:.2f} '
                          f'L{x - a * dx + b * dy:.2f},{y - a * dy - b * dx:.2f} Z"/>')

    def thread(self, u, v, d):
        """A tapped hole's thread seen end-on (ISO 6410): a thin three-quarter circle at the major diameter,
        open in its upper right quarter."""
        cx, cy = self.p(u, v)
        r = d / 2 * self.s
        self.items.append(f'<path class="d" d="M{cx:.2f},{cy - r:.2f} A{r:.2f},{r:.2f} 0 1 0 {cx + r:.2f},{cy:.2f}"/>')

    def line(self, x0, y0, x1, y1, cls="d"):
        self.items.append(f'<path class="{cls}" d="M{x0:.2f},{y0:.2f} L{x1:.2f},{y1:.2f}"/>')

    def dim_h(self, u0, u1, v_feat, v_line, label=None):
        """A horizontal dimension between u0 and u1, its line at model height v_line (extension lines from v_feat)."""
        x0, yf = self.p(u0, v_feat)
        x1, _ = self.p(u1, v_feat)
        _, y = self.p(0, v_line)
        g = 1.5 if y > yf else -1.5
        self.line(x0, yf + g * 0.6, x0, y + g)
        self.line(x1, yf + g * 0.6, x1, y + g)
        self.line(x0, y, x1, y)
        self.arrow(x0, y, x0 - x1, 0)
        self.arrow(x1, y, x1 - x0, 0)
        self.text((x0 + x1) / 2, y - 1.2, label or f(abs(u1 - u0)))

    def dim_v(self, v0, v1, u_feat, u_line, label=None):
        xf, y0 = self.p(u_feat, v0)
        _, y1 = self.p(u_feat, v1)
        x, _ = self.p(u_line, 0)
        g = 1.5 if x > xf else -1.5
        self.line(xf + g * 0.6, y0, x + g, y0)
        self.line(xf + g * 0.6, y1, x + g, y1)
        self.line(x, y0, x, y1)
        self.arrow(x, y0, 0, y0 - y1)
        self.arrow(x, y1, 0, y1 - y0)
        self.text(x - 1.2, (y0 + y1) / 2, label or f(abs(v1 - v0)), rot=-90)

    def ordinate_u(self, us, v_feat, v_line, labels=None):
        """Positions along u from the corner, each on its own extension line, the text turned upright."""
        _, yf = self.p(0, v_feat)
        _, y = self.p(0, v_line)
        g = 1 if y > yf else -1
        x0, _ = self.p(0, v_feat)
        self.line(x0, yf, x0, y)
        self.text(x0, y + g * 4.2, "0", "t")
        for i, u in enumerate(us):
            x, _ = self.p(u, v_feat)
            self.line(x, yf + g * 0.6, x, y)
            self.text(x + 1.1, y + g * 1.5 if g > 0 else y - 1.5, (labels[i] if labels else f(u)), "t",
                      "start" if g > 0 else "end", rot=-90)

    def ordinate_v(self, vs, u_feat, u_line, labels=None):
        xf, _ = self.p(u_feat, 0)
        x, _ = self.p(u_line, 0)
        g = 1 if x > xf else -1
        _, y0 = self.p(u_feat, 0)
        self.line(xf, y0, x, y0)
        self.text(x + g * 1.2, y0 + 1.2, "0", "t", "start" if g > 0 else "end")
        for i, v in enumerate(vs):
            _, y = self.p(u_feat, v)
            self.line(xf + g * 0.6, y, x, y)
            self.text(x + g * 1.2, y + 1.2, labels[i] if labels else f(v), "t", "start" if g > 0 else "end")

    def svg(self, title, note=""):
        W = self.ml + self.w * self.s + self.mr
        H = self.mt + self.h * self.s + self.mb
        style = ("<style>.o{fill:none;stroke:#1c2127;stroke-width:0.35;stroke-linejoin:round}"
                 ".h{fill:none;stroke:#9aa1a9;stroke-width:0.18;stroke-dasharray:1.4 0.9}"
                 ".x{fill:#c9ced4;stroke:#1c2127;stroke-width:0.3}"
                 ".d{fill:none;stroke:#4b5563;stroke-width:0.16}.a{fill:#4b5563}"
                 ".t{fill:#1c2127;font:2.6px ui-monospace,SFMono-Regular,Menlo,monospace}"
                 ".l{fill:#4b5563;font:2.6px system-ui,-apple-system,sans-serif}"
                 ".ttl{fill:#1c2127;font:600 3.4px system-ui,-apple-system,sans-serif}</style>")
        body = "\n".join(self.items)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.1f} {H:.1f}" width="{W * 3.2:.0f}" '
                f'role="img" aria-label="{title}"><rect width="100%" height="100%" fill="#ffffff"/>{style}'
                f'<text class="ttl" x="4" y="7">{title}</text><text class="l" x="4" y="11.5">{note}</text>{body}</svg>\n')


# ---------------------------------------------------------------- measurements on the model
def circles(shape, d, axis):
    """Centres of the circular edges of diameter d whose axis is along `axis` (0 x, 1 y, 2 z)."""
    out = []
    for e in shape.Edges:
        c = e.Curve
        if c.TypeId == "Part::GeomCircle" and abs(c.Radius * 2 - d) < 0.02 and abs(abs(c.Axis[axis]) - 1) < 1e-6:
            p = c.Center                       # a hole has a circle at each face: keep one per hole
            if not any(sum((p[k] - q[k]) ** 2 for k in range(3) if k != axis) < 0.05 ** 2 for q in out):
                out.append(p)
    return out


def section(shape, normal, at):
    """Faces of the section of `shape` by the plane through `at` with the given normal."""
    faces = []
    for sol in shape.Solids:
        for w in sol.slice(normal, normal.dot(at)):
            try:
                faces.append(Part.Face(w))
            except Part.OCCError:
                pass
    # nested wires (a hole in a section) come back as separate faces: cut the inner from the outer
    faces.sort(key=lambda q: -q.Area)
    keep = []
    for fc in faces:
        hit = next((k for k in keep if k.common(fc).Area > fc.Area * 0.999), None)
        if hit is None:
            keep.append(fc)
        else:
            keep[keep.index(hit)] = hit.cut(fc)
    return keep


dims = {"exported": datetime.date.today().isoformat(), "outside": [round(BB.XLength, 2), round(BB.YLength, 2), round(BB.ZLength, 2)]}
OUT.mkdir(parents=True, exist_ok=True)
written = []


def view_sheet(view, scale, note, extra=None, shape=None, name=None, title=None):
    u, v, w, view_title = VIEWS[view]
    shape = shape or case
    t = turn(shape, u, v, w)
    lo = t.BoundBox
    vis, hid = project(shape, view)
    sh = Sheet(lo.XLength, lo.YLength, scale)
    sh.path(vis, "o", lo)                               # hidden lines left out: the sections show the inside
    if extra:
        extra(sh, lo)
    name = name or view
    (OUT / f"case-{name}.svg").write_text(sh.svg(title or view_title, note), encoding="utf-8")
    written.append(f"case-{name}.svg")
    return sh, lo


# ---------------------------------------------------------------- tapped holes (from build/holes.json)
POSTS = ("StandoffThreads",)        # the board's M3 screws into the side blocks (posts until 2026-12-14), not the case's


def tapped_seen(view, bodies, lo, features=None, skip=()):
    """The tapped holes of these bodies that a view sees end-on (drilled away from the viewer): [(hole, u, v)],
    (u, v) from the view's lower-left corner `lo`; only the hole features named in `features` if given, none in `skip`."""
    u, v, w, _ = VIEWS[view]
    out = []
    for h in HOLES:
        if features is not None and h["feature"] not in features or h["feature"] in skip:
            continue
        if h["body"] in bodies and sum(a * b for a, b in zip(h["direction"], w)) < -0.999:
            for a in h["at"]:
                p = turn(Part.Vertex(V(*a)), u, v, w).Point
                out.append((h, p.x - lo.XMin, p.y - lo.YMin))
    return out


def callout(h, n=None):
    """'16 × M4 × 0.7-6H, 5 deep; drill Ø3.3, 6 deep, 118° point' for a hole feature (n holes)."""
    size = h["thread"].replace("x", " × ")
    thread = f"{size}-{h['class']}, " + (f"{f(h['thread_length'])} deep" if h["thread_length"] else "full depth")
    return (f"{n} × " if n else "") + f"{thread}; drill Ø{f(h['drill_d'])}, {f(h['depth'])} deep, {f(h['tip_angle'])}° point"


def mark_threads(sh, seen):
    """At the nominal size, as drawings show a thread (M4: 4 mm; Fusion's major_d is the 6H nut's, 4.11)."""
    for h, u, v in seen:
        sh.thread(u, v, float(h["thread"][1:].split("x")[0]))


def same_holes(seen):
    """One description of the hole features seen (they share a thread and depths, or the sheet says each)."""
    kinds = {callout(h) for h, _, _ in seen}
    return callout(seen[0][0], len(seen)) if len(kinds) == 1 else "; ".join(sorted(kinds))


# TOP: overall size, the raised band and hood, the four receptacle holes (ordinates from the front-left corner).
def top_extra(sh, lo):
    lid = pieces["lid"]
    rec = sorted({(round(p.x, 2), round(p.y, 2)) for p in circles(lid, 14.3, 2)})
    hx = [round(p - X0, 2) for p in sorted({x for x, _ in rec})]
    hy = [round(p - Y0, 2) for p in sorted({y for _, y in rec})]
    dims["receptacle_holes"] = {"d": 14.3, "x_from_left": hx, "y_from_front": hy}
    W, D = lo.XLength, lo.YLength
    sh.dim_h(0, W, 0, -16)
    sh.dim_v(0, D, 0, -16)
    sh.ordinate_u(hx, D, D + 10)
    sh.ordinate_v(hy, W, W + 8)
    for x, y in rec:
        cx, cy = sh.p(x - X0, y - Y0)
        sh.line(cx - 9, cy, cx + 9, cy, "h")
        sh.line(cx, cy - 9, cx, cy + 9, "h")
    seen = tapped_seen("top", ("Lid",), lo)
    mark_threads(sh, seen)
    x0, y0 = rec[0]                                    # the screw square, from the holes round the first receptacle
    near = [(u, v) for _, u, v in seen if abs(u - (x0 - X0)) < 15 and abs(v - (y0 - Y0)) < 15]
    side = max(u for u, _ in near) - min(u for u, _ in near)
    dims["receptacle_holes"]["screw_square"] = round(side, 2)
    dims["tapped_holes"] = {"lid_top": callout(seen[0][0], len(seen))}
    sh.text(*sh.p(W / 2, D * 0.62), f"4 × Ø14.3 receptacle holes, each with 4 tapped holes on a {f(side)} mm square:", "l")
    sh.text(*sh.p(W / 2, D * 0.62 - 5), callout(seen[0][0], len(seen)) + ", blind", "l")


view_sheet("top", 1.0, "Lid on. Receptacle hole centres from the outside front-left corner.", top_extra)


# TOP, LID OFF: the tapped holes for the lid's screws in the tops of the tub and the north panel.
def open_extra(sh, lo):
    W, D = lo.XLength, lo.YLength
    seen = tapped_seen("top", ("Tub", "NorthPanel"), lo, skip=POSTS)
    mark_threads(sh, seen)
    us = sorted({round(u, 2) for _, u, _ in seen})
    vs = sorted({round(v, 2) for _, _, v in seen})
    sh.dim_h(0, W, 0, -16)
    sh.dim_v(0, D, 0, -16)
    sh.ordinate_u(us, D, D + 10)
    sh.ordinate_v(vs, W, W + 8)
    dims["tapped_holes"]["lid_screws"] = {"holes": same_holes(seen), "x_from_left": us, "y_from_front": vs}
    sh.text(*sh.p(W / 2, D * 0.5), same_holes(seen) + ", blind", "l")
    posts = tapped_seen("top", ("Tub",), lo, features=POSTS)          # the board's posts: their own callout, centres
    if posts:                                                          # written beside each, not on the lid's ordinates
        mark_threads(sh, posts)
        for _, u, v in posts:
            sh.text(*sh.p(u + 5, v + 3), f"{f(u)}, {f(v)}", "l", "start")
        dims["tapped_holes"]["board_posts"] = {"holes": same_holes(posts),
                                               "at_from_front_left": sorted((round(u, 2), round(v, 2)) for _, u, v in posts)}
        sh.text(*sh.p(W / 2, D * 0.5 - 5), "Board screws in the side blocks (x, y from the front-left corner): " + same_holes(posts) + ", blind", "l")


view_sheet("top", 1.0, "Lid off: the lid screws' tapped holes in the tops of the tub and the north panel, "
           "centres from the outside front-left corner.", open_extra,
           shape=Part.makeCompound([pieces["tub"], pieces["northpanel"]]), name="top-open",
           title="TOP, LID OFF, seen from above (front at the bottom)")


# TUB FROM THE NORTH, panel off: the north panel's screws go into tapped holes in the tub's north end.
def tub_north_extra(sh, lo):
    W, H = lo.XLength, lo.YLength
    seen = tapped_seen("back", ("Tub",), lo)
    mark_threads(sh, seen)
    us = sorted({round(u, 2) for _, u, _ in seen})
    vs = sorted({round(v, 2) for _, _, v in seen})
    sh.dim_h(0, W, 0, -14)
    sh.dim_v(0, H, 0, -14)
    sh.ordinate_u(us, H, H + 9)
    sh.ordinate_v(vs, W, W + 8)
    dims["tapped_holes"]["panel_screws"] = {"holes": same_holes(seen), "u_from_left_as_seen": us, "height_from_bottom": vs}
    sh.text(*sh.p(W / 2, -7), same_holes(seen) + ", blind", "l")


view_sheet("back", 1.0, "North panel off: its screws' tapped holes in the tub's north end, "
           "centres as seen from the north; only the tub's last 12 mm, so the front wall does not show through.",
           tub_north_extra, name="tub-north", title="TUB'S NORTH END, seen from the north, panel off",
           shape=pieces["tub"].common(Part.makeBox(BB.XLength + 2, 12, BB.ZLength + 2,
                                                   V(BB.XMin - 1, pieces["tub"].BoundBox.YMax - 12, BB.ZMin - 1))))


# FRONT and NORTH PANEL: connector cutout axes, from the screw-hole pairs on each face.
def face_extra(piece, axis_d, holes_d, pitch, view):
    def extra(sh, lo):
        W, H = lo.XLength, lo.YLength
        pts = circles(pieces[piece], holes_d, 1)
        pairs = {}
        for p in pts:
            pairs.setdefault(round(p.z, 2), []).append(p.x)
        axes = []
        for z, xs in pairs.items():
            xs.sort()
            used = set()
            for i, a in enumerate(xs):
                b = next((x for x in xs[i + 1:] if abs(x - a - pitch) < 0.05), None)
                if b is not None and i not in used:
                    axes.append(((a + b) / 2, z))
        axes.sort()
        us = [round(uv(view, V(x, 0, z))[0], 2) for x, z in axes]
        zs = sorted({round(uv(view, V(0, 0, z))[1], 2) for _, z in axes})
        dims[f"{piece}_cutout_axes"] = {"u_from_left_as_seen": sorted(us), "height_from_bottom": zs}
        sh.dim_h(0, W, 0, -14)
        sh.dim_v(0, H, 0, -14)
        sh.ordinate_u(sorted(us), H, H + 9)
        sh.ordinate_v(zs, W, W + 8)
        tallest = max(uv(view, V(0, 0, BB.ZMax))[1], 0)
        sh.text(*sh.p(W / 2, -7), f"cutout axes: centre of each pair of {f(holes_d)} mm flange-screw holes, {f(pitch)} mm apart", "l")
    return extra


view_sheet("front", 1.0, "Six AT13 output cutouts; the connectors end flush with this face.",
           face_extra("tub", None, 3.94, 25.4, "front"))
view_sheet("back", 1.0, "Two ATM13 T1S cutouts in the removable north panel, flush with the connectors.",
           face_extra("northpanel", None, 4.06, 25.79, "back"))


def right_extra(sh, lo):
    W, H = lo.XLength, lo.YLength
    sh.dim_h(0, W, 0, -14)
    zs = sorted({round(z, 2) for z in (BB.ZMax - Z0, pieces["lid"].BoundBox.ZMin - Z0)})
    low = max(v.Point.z for v in pieces["tub"].Vertexes if abs(v.Point.x - BB.XMax) < 1e-6 and v.Point.y > 60) - Z0
    sh.ordinate_v(sorted({round(low + 4, 2), round(BB.ZMax - Z0, 2)}), W, W + 8)
    sh.text(*sh.p(W / 2, -7), "the step from the low lid to the raised band is the 45° sloped shoulder", "l")


view_sheet("right", 1.0, "Heights from the bottom.", right_extra)


# SECTIONS: wall, floor and lid thicknesses, cut through the model.
def section_sheet(name, normal, at, u, v, w, title, note, marks):
    faces = [fc for p in pieces.values() for fc in section(p, normal, at)]
    t = [turn(fc, u, v, w) for fc in faces]
    lo = turn(case, u, v, w).BoundBox
    sh = Sheet(lo.XLength, lo.YLength, 1.6)
    for fc in t:
        for wire in fc.Wires:
            pts = wire.discretize(Deflection=0.05)       # in order along the wire
            sh.poly([(q.x - lo.XMin, q.y - lo.YMin) for q in pts], "x")
    marks(sh, lo)
    (OUT / f"case-{name}.svg").write_text(sh.svg(title, note), encoding="utf-8")
    written.append(f"case-{name}.svg")


def thickness(shape_faces, axis, at_other, coord):
    """Run along `axis` through a section and return the solid spans [(a, b)] of the section's faces."""
    spans = []
    for fc in shape_faces:
        p0 = V(*[at_other[k] if k != axis else -1e4 for k in range(3)])
        d = V(*[1 if k == axis else 0 for k in range(3)])
        line = Part.makeLine(p0, p0 + d * 2e4)
        cm = fc.common(line)
        for e in cm.Edges:
            a, b = sorted((e.Vertexes[0].Point[axis], e.Vertexes[-1].Point[axis]))
            spans.append((round(a, 3), round(b, 3)))
    return sorted(spans)


# A-A: north-south through the middle (x 118.85): front wall, floor, north panel, lid, band and hood.
XM = (BB.XMin + BB.XMax) / 2


def marks_aa(sh, lo):
    secs = [fc for p in pieces.values() for fc in section(p, V(1, 0, 0), V(XM, 0, 0))]
    zf = (Z0 + 3 + 2)                                             # a height inside the floor... measured below
    floor = thickness(secs, 2, (XM, 60, 0), 2)
    walls = thickness(secs, 1, (XM, 0, 10), 1)
    lid = thickness(secs, 2, (XM, 60, 0), 2)
    fl = floor[0]
    fw, nw = walls[0], walls[-1]
    top = lid[-1]
    dims["section_AA"] = {"floor": round(fl[1] - fl[0], 2), "front_wall": round(fw[1] - fw[0], 2),
                          "north_wall": round(nw[1] - nw[0], 2), "low_lid": round(top[1] - top[0], 2)}
    W, H = lo.XLength, lo.YLength
    y = lambda m: m - lo.XMin
    z = lambda m: m - lo.YMin
    sh.dim_v(z(fl[0]), z(fl[1]), y(80), y(80) + 10)
    sh.dim_h(y(fw[0]), y(fw[1]), z(10), -8)
    sh.dim_h(y(nw[0]), y(nw[1]), z(10), -8)
    sh.dim_v(z(top[0]), z(top[1]), y(60), y(60) - 10)
    sh.dim_v(0, H, 0, -14)
    sh.dim_h(0, W, 0, -16)
    sh.text(*sh.p(W / 2, H + 6), f"Section A-A, north-south through the middle (x {f(XM - X0)} from the left)", "l")


section_sheet("section-aa", V(1, 0, 0), V(XM, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0),
              "SECTION A-A (seen from the east, front on the left)",
              "Cut through the middle: front wall, floor, north panel, low lid, raised band and T1S hood.", marks_aa)


# B-B: east-west at y 75 (north of the band): side walls, floor, lid with its locating lip.
YB = 75.0


def marks_bb(sh, lo):
    secs = [fc for p in pieces.values() for fc in section(p, V(0, 1, 0), V(0, YB, 0))]
    side = thickness(secs, 0, (0, YB, 10), 0)
    lid = thickness(secs, 2, (BB.XMin + 30, YB, 0), 2)
    w0, w1 = side[0], side[-1]
    dims["section_BB"] = {"west_wall": round(w0[1] - w0[0], 2), "east_wall": round(w1[1] - w1[0], 2)}
    W, H = lo.XLength, lo.YLength
    u = lambda m: m - lo.XMin
    z = lambda m: m - lo.YMin
    sh.dim_h(u(w0[0]), u(w0[1]), z(10), -8)
    sh.dim_h(u(w1[0]), u(w1[1]), z(10), -8)
    sh.dim_h(0, W, 0, -16)
    sh.dim_v(0, H, 0, -14)
    sh.text(*sh.p(W / 2, H + 6), f"Section B-B, east-west {f(YB - Y0)} from the front", "l")


section_sheet("section-bb", V(0, 1, 0), V(0, YB, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0),
              "SECTION B-B (seen from the south)",
              "Cut north of the band: side walls, floor, low lid and its locating lip, two receptacle holes.", marks_bb)

# Notes for the machine shop (user, 2026-12-12: "the notes plus 0.5 mm chamfers in the model"). The finish and the
# groove's corner radius are Parker's for a static face seal (O-Ring Handbook; parker.com's "Static O-Ring Sealing":
# sealing surfaces 32 microinches; the 0.005 to 0.015 in groove radius from Parker's face-groove table as reproduced
# by others, not read on Parker's own page). The rest are ordinary shop practice, Claude's.
NOTES = [
    "Break all sharp edges 0.2 to 0.5 mm unless shown. The case's outer edges are chamfered 0.5 × 45° in the model.",
    "Gasket groove (tops of the tub and the north panel, slopes included): deburr its edges only, 0.1 mm at most, no chamfer.",
    "Gasket groove: bottom corners R0.1 to R0.4 (a corner-radius cutter); width 2.65 and depth 1.32 mm, measured across the surface.",
    "Sealing surfaces, Ra 0.8 µm (32 µin) or better, no tool marks across the groove: the groove's bottom and the lid's faces over it, slopes included.",
    "Sloped and curved faces (slopes, their R7 ends, the lid's cones and rounds) may be finished with a ball-end cutter, meeting note 4 where it applies.",
    "M4 × 0.7 threaded holes: countersink 90° to 4.3 mm at the entry.",
]
_in = lambda body, posts=False: sum(len(h["at"]) for h in HOLES if h["body"] == body and (h["feature"] in POSTS) == posts)
_case = sorted({callout(h) for h in HOLES if h["feature"] not in POSTS})
_posts = sorted({callout(h) for h in HOLES if h["feature"] in POSTS})
NOTES.append(f"Tapped holes, all blind ({sum(len(h['at']) for h in HOLES)}: {_in('Lid')} in the lid's top round the four "
             f"power receptacles, {_in('Tub') + _in('NorthPanel')} in the tops and the north end of the tub and the north "
             f"panel: {'; '.join(_case)}" + (f"; {_in('Tub', True)} for the board's screws in the side blocks: {'; '.join(_posts)}"
             if _posts else "") + "). Do not break through into the cavity.")
import textwrap                                            # noqa: E402
rows = [(f"{k}." if i == 0 else "", part) for k, line in enumerate(NOTES, 1) for i, part in enumerate(textwrap.wrap(line, 98))]
sh = Sheet(178, 8 + 4.2 * len(rows) + 1.4 * len(NOTES), 1, margin=(4, 14, 4, 2))
for r, (num, part) in enumerate(rows):
    y = 20 + r * 4.2 + 1.4 * sum(1 for n, _ in rows[1:r + 1] if n)     # a little more space before each note
    sh.text(6, y, num, "l", "start")
    sh.text(10, y, part, "l", "start")
(OUT / "case-notes.svg").write_text(sh.svg("NOTES", "For the machined aluminium case, all three pieces."), encoding="utf-8")
written.append("case-notes.svg")
dims["notes"] = NOTES

(OUT / "case-dimensions.json").write_text(json.dumps(dims, indent=1) + "\n", encoding="utf-8")
print("DRAWINGS", ", ".join(written))
print("DIMS", json.dumps(dims))
