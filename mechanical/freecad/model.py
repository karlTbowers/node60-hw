"""The enclosure's FreeCAD model: created once by script, then owned by whoever edits it.

Run through mechanical/build.py (it sets the environment and calls freecadcmd):

    create  builds node60-enclosure.FCStd from nothing: a `params` spreadsheet and a Part Design
            body whose sketches and features take every dimension from it by expression.
            Run once; it refuses to overwrite an existing file.
    update  the normal run. Opens the file, writes the current parameter values into the
            `params` spreadsheet and nothing else, recomputes, saves, exports STEP. Features added
            by hand in FreeCAD are not touched.

Frame: the enclosure's (origin front-left-bottom outer corner, x east, y north, z up), in mm.

Three bodies: Tub, NorthPanel, Lid, with the joint the user chose on 2026-12-09 (walls 8 mm thicker
outward on the sides, the front wall and north panel as thick as their connectors are long, floor 8 mm, a locating lip under the lid, M4 screws, and sloped shoulders where the lid's seat changes level).
Version 15's inside is unchanged; the added material lies at negative x, y and z. Not designed yet,
so not modelled: the threads themselves, screw head recesses, the gasket and the four steps in its
line, the lid's hard stop, any radius, how the board is held, a vent, mounting.

Each body is checked against a solid built another way (joint-study/joint.py and seal.py, plain
boxes, cylinders and prisms from the same numbers): no volume may be unshared. With overridden parameters the check
is skipped, since that script reads the placement scripts directly.
"""
import json
import os
import sys
from pathlib import Path

import FreeCAD as App
import Part
import Sketcher

MECH = Path(os.environ["NODE60_MECH"])
FCSTD = Path(os.environ.get("NODE60_FCSTD", MECH / "node60-enclosure.FCStd"))
PARAMS = Path(os.environ.get("NODE60_PARAMS", MECH / "build" / "params.json"))
STEP = Path(os.environ.get("NODE60_STEP", MECH / "build" / "lid-freecad.step"))   # the lid; the others go beside it
V = App.Vector


def load_params():
    return json.loads(PARAMS.read_text())


# ---------------------------------------------------------------- parameter sheet
def write_sheet(doc, data, create=False):
    """Put the parameter values into the `params` sheet. Returns (changed, added, stale) names."""
    p = data["params"]
    sheet = doc.getObject("params")
    if create:
        sheet = doc.addObject("Spreadsheet::Sheet", "params")
        for col, head in zip("ABC", ("parameter", "value", "set by")):
            sheet.set(f"{col}1", head)
    have = {}
    row = 2
    while sheet.getAlias(f"B{row}"):          # the alias on the value cell is the parameter's name
        have[sheet.getAlias(f"B{row}")] = row
        row += 1
    changed, added = [], []
    for name, value in p.items():
        r = have.get(name)
        if r is None:
            r, row = row, row + 1
            sheet.set(f"A{r}", name)
            sheet.setAlias(f"B{r}", name)
            sheet.set(f"C{r}", "mechanical/params.py")
            added.append(name)
        new = f"{value:.6f}".rstrip("0").rstrip(".") + " mm"
        old = sheet.getContents(f"B{r}").lstrip("=")
        if old != new:
            sheet.set(f"B{r}", new)
            if name not in added:
                changed.append(f"{name}: {old} -> {new}")
    stale = [n for n in have if n not in p]
    sheet.set("E1", "source")
    sheet.set("E2", f"version {data['version']}" + (", WITH OVERRIDES" if data["overrides"] else ""))
    return changed, added, stale


# ---------------------------------------------------------------- sketch helpers
class Sk:
    """A sketch whose every dimension is an expression on `params`.

    plane "XY": parallel to XY at height `at`; sketch (x, y) = model (x, y).
    plane "XZ": parallel to XZ at model y = `at`; sketch (x, y) = model (x, z); its normal is -y.
    plane "YZ": parallel to YZ at model x = `at`; sketch (x, y) = model (y, z); its normal is +x.
    """

    def __init__(self, body, name, at, p, plane="XY"):
        self.p = p
        self.s = body.newObject("Sketcher::SketchObject", name)
        ref = next(o for o in body.Origin.OriginFeatures if o.Role == f"{plane}_Plane")
        self.s.AttachmentSupport = [(ref, "")]
        self.s.MapMode = "FlatFace"
        off = f"-({at})" if plane == "XZ" else at
        self.s.AttachmentOffset = App.Placement(V(0, 0, self.val(off)), App.Rotation())
        self.s.setExpression("AttachmentOffset.Base.z", off)

    def val(self, expr):
        """The expression's value now, to draw the geometry near where the constraints will hold it."""
        return eval(expr.replace("params.", "").replace(" mm", ""), {}, self.p) if expr else 0.0

    def dim(self, kind, geo, pos, expr, name):
        """Hold a point's x or y at `expr` from the origin."""
        c = self.s.addConstraint(Sketcher.Constraint(kind, -1, 1, geo, pos, self.val(expr)))
        self.s.renameConstraint(c, name)
        self.s.setExpression(f"Constraints.{name}", expr)

    def rect(self, name, x0, x1, y0, y1):
        X0, X1, Y0, Y1 = (self.val(e) for e in (x0, x1, y0, y1))
        pts = [(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)]
        i = self.s.GeometryCount
        for k in range(4):
            self.s.addGeometry(Part.LineSegment(V(*pts[k], 0), V(*pts[(k + 1) % 4], 0)), False)
        for k in range(4):
            self.s.addConstraint(Sketcher.Constraint("Coincident", i + k, 2, i + (k + 1) % 4, 1))
        for k, kind in enumerate(("Horizontal", "Vertical", "Horizontal", "Vertical")):
            self.s.addConstraint(Sketcher.Constraint(kind, i + k))
        self.dim("DistanceX", i, 1, x0, f"{name}_x0")
        self.dim("DistanceX", i + 1, 1, x1, f"{name}_x1")
        self.dim("DistanceY", i, 1, y0, f"{name}_y0")
        self.dim("DistanceY", i + 2, 1, y1, f"{name}_y1")

    def rrect(self, name, x0, x1, y0, y1, r_lo, r_hi):
        """A rectangle with rounded corners: radius r_lo on the two at y0, r_hi on the two at y1."""
        X0, X1, Y0, Y1, RL, RH = (self.val(e) for e in (x0, x1, y0, y1, r_lo, r_hi))
        import math
        # corners in order: (x0,y0) (x1,y0) (x1,y1) (x0,y1); each arc's centre, start angle, radius
        cs = [((X0 + RL, Y0 + RL), 180, RL, (f"({x0} + {r_lo})", f"({y0} + {r_lo})"), r_lo),
              ((X1 - RL, Y0 + RL), 270, RL, (f"({x1} - {r_lo})", f"({y0} + {r_lo})"), r_lo),
              ((X1 - RH, Y1 - RH), 0, RH, (f"({x1} - {r_hi})", f"({y1} - {r_hi})"), r_hi),
              ((X0 + RH, Y1 - RH), 90, RH, (f"({x0} + {r_hi})", f"({y1} - {r_hi})"), r_hi)]
        arcs, ends = [], []
        for k, ((cx, cy), a0, r, (ex, ey), er) in enumerate(cs):
            i = self.s.addGeometry(Part.ArcOfCircle(Part.Circle(V(cx, cy, 0), V(0, 0, 1), r), math.radians(a0), math.radians(a0 + 90)), False)
            c = self.s.addConstraint(Sketcher.Constraint("Radius", i, r))
            self.s.renameConstraint(c, f"{name}_r{k}")
            self.s.setExpression(f"Constraints.{name}_r{k}", er)
            self.dim("DistanceX", i, 3, ex, f"{name}_cx{k}")
            self.dim("DistanceY", i, 3, ey, f"{name}_cy{k}")
            arcs.append(i)
            ends.append(((cx + r * math.cos(math.radians(a0)), cy + r * math.sin(math.radians(a0))),
                         (cx + r * math.cos(math.radians(a0 + 90)), cy + r * math.sin(math.radians(a0 + 90)))))
        for k in range(4):                      # a line from each arc's end to the next arc's start, tangent at both
            n = (k + 1) % 4
            i = self.s.addGeometry(Part.LineSegment(V(*ends[k][1], 0), V(*ends[n][0], 0)), False)
            self.s.addConstraint(Sketcher.Constraint("Tangent", i, 1, arcs[k], 2))
            self.s.addConstraint(Sketcher.Constraint("Tangent", i, 2, arcs[n], 1))

    def poly(self, name, pts):
        """A closed polygon, every corner held at its (x, y) expressions."""
        P = [(self.val(a), self.val(b)) for a, b in pts]
        i, n = self.s.GeometryCount, len(pts)
        for k in range(n):
            self.s.addGeometry(Part.LineSegment(V(*P[k], 0), V(*P[(k + 1) % n], 0)), False)
        for k in range(n):
            self.s.addConstraint(Sketcher.Constraint("Coincident", i + k, 2, i + (k + 1) % n, 1))
        for k, (a, b) in enumerate(pts):
            self.dim("DistanceX", i + k, 1, a, f"{name}_x{k}")
            self.dim("DistanceY", i + k, 1, b, f"{name}_y{k}")

    def circle(self, name, x, y, d):
        i = self.s.addGeometry(Part.Circle(V(self.val(x), self.val(y), 0), V(0, 0, 1), self.val(d) / 2), False)
        c = self.s.addConstraint(Sketcher.Constraint("Diameter", i, self.val(d)))
        self.s.renameConstraint(c, f"{name}_d")
        self.s.setExpression(f"Constraints.{name}_d", d)
        self.dim("DistanceX", i, 3, x, f"{name}_x")
        self.dim("DistanceY", i, 3, y, f"{name}_y")


def feature(body, kind, name, sketch, length=None, **props):
    f = body.newObject(f"PartDesign::{kind}", name)
    f.Profile = sketch.s
    if length:
        f.setExpression("Length", length)
    for k, v in props.items():
        setattr(f, k, v)
    sketch.s.Visibility = False
    return f


# ---------------------------------------------------------------- shared expressions
X, Y, W, R = "params.outside_x", "params.outside_y", "params.wall", "params.rim"
SEAT = "(params.low_z - params.lid_t)"            # wall top under the low lid
HI = "(params.front_z - params.lid_t)"            # wall top under the band
HIH = "(params.hood_z - params.lid_t)"            # north panel's top under the hood
BY = "(params.front_y1 - params.riser_t)"            # the band's riser is y BY to front_y1
YN = "(params.outside_y - params.wall)"           # the tub ends here; the north panel starts
FZ = "(params.wall - params.floor_t)"             # the flat bottom
XR, NR = f"({X} + {R})", f"(-{R})"
YF = "(params.wall - params.front_wall_t)"        # the front wall's outer face, flush with the output connectors
YNO = f"({YN} + params.north_wall_t)"             # the north panel's outer face, flush with the T1S connectors
XS, NS, YS = f"({X} + {R} / 2)", f"(-{R} / 2)", f"({Y} + {R} / 2)"      # screw centre lines
HX0, HX1 = "(params.hood_x0 + params.riser_t)", "(params.hood_x1 - params.riser_t)"       # inside the hood's side walls
OUTPUTS = ("J904", "J905", "J906", "J907", "J908", "J909")
T1S = ("J912", "J903")
RECEPTACLES = ("J910", "J911", "J901", "J902")
THROUGH = 1                                       # Pocket.Type: through all


def connector(body, p, refs, key, y_out, y_in, out_reversed):
    """Each wall connector's panel cutout with its two flange-screw holes, through the whole wall, with the
    inside corner radii a cutter can make there (the slot's as Amphenol's drawing, the rest cutout_small_r).
    (Until 2026-12-09 a relief pocket thinned the wall to 3 mm round each connector; Amphenol's plug
    models showed the plugs clear an 11 mm wall, and the user had the pockets removed.)
    y_out: the wall's outside face; y_in: its inside face."""
    z = f"params.{key}_z"
    a, b, c = (f"({z} - params.{key}_near)", f"({z} - params.{key}_near + params.{key}_full)",
               f"({z} - params.{key}_near + params.{key}_total)")
    s = Sk(body, "CutoutSlotSketch", y_in if out_reversed else y_out, p, "XZ")
    for ref in refs:
        s.rrect(ref, f"params.{ref}_x - params.{key}_w / 2", f"params.{ref}_x + params.{key}_w / 2", a, b,
                f"params.{key}_corner", f"params.{key}_corner_hi")
        for sx, t in (("-", "w"), ("+", "e")):
            s.circle(f"{ref}_screw_{t}", f"params.{ref}_x {sx} params.{key}_holes / 2", z, f"params.{key}_hole_d")
    feature(body, "Pocket", "CutoutSlots", s, Type=THROUGH)
    s = Sk(body, "CutoutTabSketch", y_in if out_reversed else y_out, p, "XZ")
    for ref in refs:
        s.rrect(ref, f"params.{ref}_x - params.{key}_tab / 2", f"params.{ref}_x + params.{key}_tab / 2", f"({b} - 1 mm)", c,
                "params.cutout_small_r", "params.cutout_small_r")       # starts 1 mm inside the slot, so the two join
    feature(body, "Pocket", "CutoutTabs", s, Type=THROUGH)


# Sloped shoulders: the wall's wedge (the step filled in), the lid's strip over it (with the fin that joins it
# to the low plate) and the groove along it, as corners (along, z). `a` is where the high seat ends, `d` +1 or -1
# the way down, `run` the slope's length in plan.
def wedge(a, d, run):
    return [(a, SEAT), (a, HI), (f"({a} {d} {run})", SEAT)]


def strip(a, d, run):
    return [(a, SEAT), (f"({a} {d} {run})", SEAT), (f"({a} {d} {run})", "params.low_z"), (a, "params.front_z")]


def groove(a, d, run):
    return [(a, HI), (f"({a} {d} {run})", SEAT), (f"({a} {d} {run})", f"({SEAT} + params.groove_d)"), (a, f"({HI} + params.groove_d)")]


RS, RH, HP = "params.slope_side_run", "params.slope_hood_run", "params.hip_run"
A = "params.front_y1"                             # the side walls' high seat ends at the band's outer face


def lid_screws(level):
    """(name, x, y) of the lid screws whose seat is at `level`: "hi" under the band, "low", "panel_low", "panel_hi"."""
    mids = [(f"front_{k}", f"((params.{a}_x + params.{b}_x) / 2)", NS) for k, (a, b) in enumerate(zip(OUTPUTS, OUTPUTS[1:]), 1)]
    sides = [(f"{n}_{k}", x, f"params.lid_screw_y{k}") for n, x in (("west", NS), ("east", XS)) for k in (1, 2, 3, 4)]
    return {"hi": [("front_w", NS, NS), ("front_e", XS, NS)] + mids + [t for t in sides if t[0].endswith("_1")],
            "low": [t for t in sides if not t[0].endswith("_1")],
            "panel_low": [("north_w", "params.lid_screw_north_x", YS), ("north_e", f"({X} - params.lid_screw_north_x)", YS)],
            "panel_hi": [(f"hood_{t}", f"((params.hood_x0 + params.hood_x1) / 2 {sg} params.lid_screw_hood_dx)", YS)
                         for sg, t in (("-", "w"), ("+", "e"))]}[level]


def panel_screws():
    """(name, x, z) of the north panel's screws: two into each side-wall end, five into the floor's edge."""
    mid = f"(({W} + {FZ}) / 2)"
    ends = [(f"{n}_{k}", x, f"params.panel_screw_z{k}") for n, x in (("west", NS), ("east", XS)) for k in (1, 2)]
    floor = [("floor_1", "params.panel_screw_x1", mid), ("floor_2", "params.panel_screw_x2", mid), ("floor_3", f"({X} / 2)", mid),
             ("floor_4", f"({X} - params.panel_screw_x2)", mid), ("floor_5", f"({X} - params.panel_screw_x1)", mid)]
    return ends + floor


def holes(body, p, name, at, where, d, length=None, plane="XY", **props):
    s = Sk(body, f"{name}Sketch", at, p, plane)
    for n, a, b in where:
        s.circle(n, a, b, d)
    return feature(body, "Pocket", name, s, length, **props)


def upright_radius(doc, body, name, radius, zmax, corners):
    """Round the body's upright edges that stand at the given (x, y) corners and end below zmax."""
    tip = body.Tip
    doc.recompute()
    names = []
    for i, e in enumerate(tip.Shape.Edges, 1):
        if len(e.Vertexes) != 2 or e.Curve.TypeId != "Part::GeomLine":
            continue
        a, b = e.Vertexes[0].Point, e.Vertexes[1].Point
        if abs(a.x - b.x) < 1e-6 and abs(a.y - b.y) < 1e-6 and abs(a.z - b.z) > 1e-6 and max(a.z, b.z) < zmax \
                and any(abs(a.x - u) < 1e-6 and abs(a.y - v) < 1e-6 for u, v in corners):
            names.append(f"Edge{i}")
    assert len(names) == len(corners), names
    f = body.newObject("PartDesign::Fillet", name)
    f.Base = (tip, names)
    f.setExpression("Radius", radius)
    return f


# ---------------------------------------------------------------- the tub
def create_tub(doc, p):
    body = doc.addObject("PartDesign::Body", "Tub")
    s = Sk(body, "BlockSketch", FZ, p)
    s.rect("block", NR, XR, YF, YN)
    feature(body, "Pad", "Block", s, f"{HI} - {FZ}")
    s = Sk(body, "LowTopSketch", HI, p)                        # north of the band the walls stop under the low lid
    s.rect("low", f"{NR} - 1 mm", f"{XR} + 1 mm", A, f"{YN} + 1 mm")
    feature(body, "Pocket", "LowTop", s, f"{HI} - {SEAT}")
    s = Sk(body, "CavitySketch", HI, p)                        # version 15's inside, open to the north
    s.rect("cavity", W, f"({X} - {W})", W, f"{YN} + 1 mm")
    feature(body, "Pocket", "Cavity", s, f"{HI} - {W}")
    connector(body, p, OUTPUTS, "at13", YF, W, False)
    holes(body, p, "LidThreadsHigh", HI, lid_screws("hi"), "params.tap_d", "params.thread")
    holes(body, p, "LidThreadsLow", SEAT, lid_screws("low"), "params.tap_d", "params.thread")
    holes(body, p, "PanelThreads", YN, panel_screws(), "params.tap_d", "params.thread", "XZ", Reversed=True)
    for name, x0, length in (("SlopeWest", NR, f"{R} + {W}"), ("SlopeEast", f"({X} - {W})", f"{W} + {R}")):
        s = Sk(body, f"{name}Sketch", x0, p, "YZ")           # the side wall slopes down north of the band
        s.poly("slope", wedge(A, "+", RS))
        feature(body, "Pad", name, s, length)
    # The cavity's two front corners (its other two are at the north panel); the board's corners are rounded for it.
    upright_radius(doc, body, "CavityRadius", "params.cavity_r", 1e9,
                   [(p["wall"], p["wall"]), (p["outside_x"] - p["wall"], p["wall"])])
    return body


# ---------------------------------------------------------------- the north panel
def create_panel(doc, p):
    body = doc.addObject("PartDesign::Body", "NorthPanel")
    s = Sk(body, "PlateSketch", FZ, p)
    s.rect("plate", NR, XR, YN, YNO)
    feature(body, "Pad", "Plate", s, f"{SEAT} - {FZ}")
    s = Sk(body, "TallSketch", SEAT, p)                        # under the hood it stands to the hood's cap
    s.rect("tall", "params.hood_x0", "params.hood_x1", YN, YNO)
    feature(body, "Pad", "Tall", s, f"{HIH} - {SEAT}")
    connector(body, p, T1S, "atm13", YNO, YN, True)
    holes(body, p, "ScrewHoles", YN, panel_screws(), "params.clear_d", None, "XZ", Type=THROUGH)
    holes(body, p, "LidThreadsLow", SEAT, lid_screws("panel_low"), "params.tap_d", "params.thread")
    holes(body, p, "LidThreadsHigh", HIH, lid_screws("panel_hi"), "params.tap_d", "params.thread")
    s = Sk(body, "SlopeSketch", YN, p, "XZ")                   # the tall section slopes down either side of the hood
    s.poly("west", wedge("params.hood_x0", "-", RH))
    s.poly("east", wedge("params.hood_x1", "+", RH))
    feature(body, "Pad", "Slopes", s, "params.north_wall_t", Reversed=True)
    return body


# ---------------------------------------------------------------- the lid
def create_lid(doc, p):
    body = doc.addObject("PartDesign::Body", "Lid")
    s = Sk(body, "LowPlateSketch", SEAT, p)
    s.rect("plate", NR, XR, YF, YNO)
    feature(body, "Pad", "LowPlate", s, "params.lid_t")

    # Raised front band: a block the full width, hollowed from below; what stays is the cap and the
    # riser on its north edge. Its other three sides are the tub's walls.
    s = Sk(body, "FrontBandSketch", SEAT, p)
    s.rect("band", NR, XR, YF, "params.front_y1")
    feature(body, "Pad", "FrontBand", s, "params.front_z - params.low_z + params.lid_t")
    s = Sk(body, "FrontBandInsideSketch", HI, p)
    s.rect("inside", f"{NR} - 1 mm", f"{XR} + 1 mm", f"{YF} - 1 mm", BY)
    feature(body, "Pocket", "FrontBandInside", s, "params.front_z - params.low_z")

    # T1S hood: the same, with risers on its west, south and east edges; its north side is the north panel.
    s = Sk(body, "HoodSketch", SEAT, p)
    s.rect("hood", "params.hood_x0", "params.hood_x1", "params.hood_y0", YNO)
    feature(body, "Pad", "Hood", s, "params.hood_z - params.low_z + params.lid_t")
    s = Sk(body, "HoodInsideSketch", HIH, p)
    s.rect("inside", HX0, HX1, "(params.hood_y0 + params.riser_t)", f"{YNO} + 1 mm")
    feature(body, "Pocket", "HoodInside", s, "params.hood_z - params.low_z")

    # Screw bosses under the low plate: four per receptacle, on its screw square.
    s = Sk(body, "BossSketch", SEAT, p)
    for ref in RECEPTACLES:
        for sx, tx in (("-", "w"), ("+", "e")):
            for sy, ty in (("-", "s"), ("+", "n")):
                s.circle(f"{ref}_{ty}{tx}", f"params.{ref}_x {sx} params.rec_square / 2",
                         f"params.{ref}_y {sy} params.rec_square / 2", "params.boss_d")
    feature(body, "Pad", "Bosses", s, "params.boss_h", Reversed=True)

    # Locating lip: inside the two side walls north of the band, and inside the north panel either
    # side of the hood. Under the band and the hood the connectors leave no room for one.
    lt = "params.lip_t"
    s = Sk(body, "LipSidesSketch", SEAT, p)
    s.rect("west", W, f"({W} + {lt})", f"({BY} + 2 * {W})", f"({YN} - {lt})")
    s.rect("east", f"({X} - {W} - {lt})", f"({X} - {W})", f"({BY} + 2 * {W})", f"({YN} - {lt})")
    feature(body, "Pad", "LipSides", s, "params.lip_h", Reversed=True)
    s = Sk(body, "LipNorthSketch", SEAT, p)
    s.rect("west", W, "(params.hood_x0 - 1 mm)", f"({YN} - {lt})", YN)
    s.rect("east", "(params.hood_x1 + 1 mm)", f"({X} - {W})", f"({YN} - {lt})", YN)
    feature(body, "Pad", "LipNorth", s, "params.lip_h", Reversed=True)

    # Gasket groove over the middle of the 3 mm wall, on each level run of the joint. The four steps
    # between the levels are not designed: the groove stops at them.
    g0, g1 = f"(({W} - params.groove_w) / 2)", f"(({W} + params.groove_w) / 2)"
    for name, at, rects in (
            ("GrooveLowSides", SEAT, [("west", g0, g1, "params.front_y1", f"({Y} - {g0})"),
                                      ("east", f"({X} - {g1})", f"({X} - {g0})", "params.front_y1", f"({Y} - {g0})")]),
            ("GrooveLowNorth", SEAT, [("west", g1, "params.hood_x0", f"({Y} - {g1})", f"({Y} - {g0})"),
                                      ("east", "params.hood_x1", f"({X} - {g1})", f"({Y} - {g1})", f"({Y} - {g0})")]),
            ("GrooveFront", HI, [("front", g0, f"({X} - {g0})", g0, g1)]),
            ("GrooveBandSides", HI, [("west", g0, g1, g1, A), ("east", f"({X} - {g1})", f"({X} - {g0})", g1, A)]),
            ("GrooveHood", HIH, [("hood", "params.hood_x0", "params.hood_x1", f"({Y} - {g1})", f"({Y} - {g0})")])):
        s = Sk(body, f"{name}Sketch", at, p)
        for r in rects:
            s.rect(*r)
        feature(body, "Pocket", name, s, "params.groove_d", Reversed=True)

    s = Sk(body, "ReceptacleHoleSketch", "params.low_z", p)
    for ref in RECEPTACLES:
        s.circle(ref, f"params.{ref}_x", f"params.{ref}_y", "params.rec_d")
    feature(body, "Pocket", "ReceptacleHoles", s, Type=THROUGH)
    every = [t for level in ("hi", "low", "panel_low", "panel_hi") for t in lid_screws(level)]
    holes(body, p, "ScrewHoles", "params.front_z", every, "params.clear_d", None, Type=THROUGH)

    # Sloped shoulders. Each slope starts at the outer edge of the band or the hood, so its top runs on from
    # theirs. Over each slope the lid is a block 4 mm thick (measured upright) that reaches just inside the
    # wall to join the low plate, and is hipped: it also slopes away along the other axis, so no square end or
    # upright inside corner is left. Then the wall's own shape is taken out from under it, the gasket groove
    # runs up the slope, and the band's and the hood's top edges are chamfered.
    g0, g1 = f"(({W} - params.groove_w) / 2)", f"(({W} + params.groove_w) / 2)"
    TOP, LOW, C = "params.front_z", "params.low_z", "params.edge_chamfer"
    hx0, hx1 = "params.hood_x0", "params.hood_x1"
    ys, yn = f"({YN} - {W} - {HP})", f"({YN} - {W})"            # the hood blocks' hips run from ys up to yn
    sides = (("West", NR, NR, g0), ("East", f"({X} - 2 * {W} - {HP})", f"({X} - {W})", f"({X} - {g1})"))
    for name, x_block, x_wall, x_groove in sides:
        s = Sk(body, f"SlopeBlock{name}Sketch", x_block, p, "YZ")
        s.poly("block", strip(A, "+", RS))
        feature(body, "Pad", f"SlopeBlock{name}", s, f"{R} + 2 * {W} + {HP}")
    s = Sk(body, "SlopeBlockHoodSketch", ys, p, "XZ")
    s.poly("west", strip(hx0, "-", RH))
    s.poly("east", strip(hx1, "+", RH))
    feature(body, "Pad", "SlopeBlockHood", s, f"{W} + {HP} + params.north_wall_t", Reversed=True)
    s = Sk(body, "HipSidesSketch", A, p, "XZ")                  # the side blocks slope away toward the middle
    for name, e, d in (("west", f"(2 * {W})", "+"), ("east", f"({X} - 2 * {W})", "-")):
        s.poly(name, [(e, TOP), (f"({e} {d} {HP})", LOW), (f"({e} {d} {HP})", f"({TOP} + 1 mm)"), (e, f"({TOP} + 1 mm)")])
    feature(body, "Pocket", "HipSides", s, RS)
    for name, x in (("West", f"({hx0} - {RH})"), ("East", hx1)):  # the hood blocks slope away toward the south
        s = Sk(body, f"HipHood{name}Sketch", x, p, "YZ")
        s.poly("hip", [(ys, LOW), (ys, f"({TOP} + 1 mm)"), (yn, f"({TOP} + 1 mm)"), (yn, TOP)])
        feature(body, "Pocket", f"HipHood{name}", s, RH, Reversed=True)
    for name, x_block, x_wall, x_groove in sides:               # the side walls' slopes, and their high seat under the riser
        s = Sk(body, f"SlopeSeat{name}Sketch", x_wall, p, "YZ")
        s.poly("seat", wedge(A, "+", RS))
        feature(body, "Pocket", f"SlopeSeat{name}", s, f"{W} + {R}", Reversed=True)
    s = Sk(body, "BandSeatSketch", HI, p)
    s.rect("west", f"{NR} - 1 mm", W, BY, A)
    s.rect("east", f"({X} - {W})", f"{XR} + 1 mm", BY, A)
    feature(body, "Pocket", "BandSeat", s, f"{HI} - {SEAT}")
    s = Sk(body, "SlopeSeatHoodSketch", YN, p, "XZ")            # the north panel's slopes, and its tall section's ends
    s.poly("west", wedge(hx0, "-", RH))
    s.poly("east", wedge(hx1, "+", RH))
    feature(body, "Pocket", "SlopeSeatHood", s, "params.north_wall_t")
    s = Sk(body, "HoodSeatSketch", HIH, p)
    s.rect("west", hx0, HX0, YN, f"{YNO} + 1 mm")
    s.rect("east", HX1, hx1, YN, f"{YNO} + 1 mm")
    feature(body, "Pocket", "HoodSeat", s, f"{HIH} - {SEAT}")
    for name, x_block, x_wall, x_groove in sides:
        s = Sk(body, f"SlopeGroove{name}Sketch", x_groove, p, "YZ")
        s.poly("groove", groove(A, "+", RS))
        feature(body, "Pocket", f"SlopeGroove{name}", s, "params.groove_w", Reversed=True)
    s = Sk(body, "SlopeGrooveHoodSketch", f"({Y} - {g1})", p, "XZ")
    s.poly("west", groove(hx0, "-", RH))
    s.poly("east", groove(hx1, "+", RH))
    feature(body, "Pocket", "SlopeGrooveHood", s, "params.groove_w")
    s = Sk(body, "ChamferBandSketch", f"(2 * {W})", p, "YZ")    # top edges: the band's north edge, the hood's south and sides
    s.poly("edge", [(f"({A} - {C})", TOP), (A, TOP), (A, f"({TOP} - {C})")])
    feature(body, "Pocket", "ChamferBand", s, f"{X} - 4 * {W}", Reversed=True)
    s = Sk(body, "ChamferHoodSouthSketch", hx0, p, "YZ")
    s.poly("edge", [("params.hood_y0", f"({TOP} - {C})"), ("params.hood_y0", TOP), (f"(params.hood_y0 + {C})", TOP)])
    feature(body, "Pocket", "ChamferHoodSouth", s, f"{hx1} - {hx0}", Reversed=True)
    s = Sk(body, "ChamferHoodSidesSketch", "params.hood_y0", p, "XZ")
    s.poly("west", [(hx0, f"({TOP} - {C})"), (hx0, TOP), (f"({hx0} + {C})", TOP)])
    s.poly("east", [(hx1, f"({TOP} - {C})"), (hx1, TOP), (f"({hx1} - {C})", TOP)])
    feature(body, "Pocket", "ChamferHoodSides", s, f"{yn} - params.hood_y0")

    # Inside corner radius: the hood's two inside corners (its other two are at the north panel).
    upright_radius(doc, body, "HoodInsideRadius", "params.inside_r", p["hood_z"] - p["lid_t"] + 0.01,
                   [(p["hood_x0"] + p["riser_t"], p["hood_y0"] + p["riser_t"]), (p["hood_x1"] - p["riser_t"], p["hood_y0"] + p["riser_t"])])
    return body


BODIES = {"Tub": create_tub, "NorthPanel": create_panel, "Lid": create_lid}


# ---------------------------------------------------------------- checks, save, export
def problems(doc):
    """Recompute and list everything that did not come out valid."""
    doc.recompute()
    out = [f"{o.Name}: {', '.join(o.State)}" for o in doc.Objects if set(o.State) & {"Invalid", "Error", "Touched"}]
    for o in doc.Objects:
        if o.isDerivedFrom("Sketcher::SketchObject"):
            dof = o.solve()
            if dof != 0:
                out.append(f"{o.Name}: {'not solved' if dof < 0 else f'{dof} degrees of freedom left'}")
    for name in BODIES:
        sh = doc.getObject(name).Shape
        if not sh.isValid() or len(sh.Solids) != 1:
            out.append(f"{name}: valid {sh.isValid()}, {len(sh.Solids)} solids")
    return out


def against_reference(doc):
    """Each body against the same piece built from boxes and cylinders (joint-study/joint.py)."""
    os.environ["NODE60_JOINT_LIB"] = os.environ["NODE60_SEAL_LIB"] = "1"
    sys.path.insert(0, str(MECH / "joint-study"))
    import seal
    ref = seal.slope()[0]
    bad = []
    for name, r in ref.items():
        sh = doc.getObject(name).Shape
        extra, missing = sh.cut(r).Volume, r.cut(sh).Volume
        print(f"{name.lower()}: against the reference solid: {extra:.6f} mm3 extra, {missing:.6f} mm3 missing")
        if extra + missing > 0.01:
            bad.append(name)
    return bad


def finish(doc, data, save=True):
    bad = problems(doc)
    for b in bad:
        print("PROBLEM", b)
    if bad:
        raise SystemExit(1)
    if data["overrides"]:
        print("reference check skipped: parameters are overridden")
    else:
        for name in against_reference(doc):
            print("PROBLEM", name, "differs from its reference solid")
            bad.append(name)
    if bad:
        raise SystemExit(1)
    if not doc.FileName:
        doc.saveAs(str(FCSTD))
    elif save:
        doc.save()
    STEP.parent.mkdir(exist_ok=True)
    scripted = {"Tub": 11, "NorthPanel": 8, "Lid": 33}
    for name in BODIES:
        b = doc.getObject(name)
        path = STEP if name == "Lid" else STEP.with_name(STEP.name.replace("lid", name.lower()))
        b.Shape.exportStep(str(path))
        bb = b.Shape.BoundBox
        feats = [o.Name for o in b.Group if o.isDerivedFrom("PartDesign::Feature")]
        print(f"{name.lower()}: volume {b.Shape.Volume:.3f} mm3, box {bb.XLength:.3f} x {bb.YLength:.3f} x {bb.ZLength:.3f}, "
              f"z {bb.ZMin:.3f} to {bb.ZMax:.3f}, {len(feats)} features, after the scripted ones: {feats[scripted[name]:]}")
    print(f"saved {FCSTD.name}, exported STEP" if save else f"saved nothing ({FCSTD.name} is up to date), exported STEP")


def main():
    do, data = os.environ.get("NODE60_DO", "update"), load_params()
    if do == "create":
        if FCSTD.exists():
            raise SystemExit(f"{FCSTD} exists: it is edited by hand, so it is never rebuilt. Use update.")
        doc = App.newDocument("node60_enclosure")
        # FreeCAD names every edge and face by how it was made, so a fillet stays on its edge when the
        # model under it changes. By default it shortens those names to hashes, and in 1.1.4 the hash of
        # an unchanged name came out different after each recompute (found 2026-12-09: a fillet on a hood
        # corner went invalid as soon as hood_x0 changed, and so did one on a lone padded box). With the
        # shortening off the names are stable. The setting is stored in the file; leave it off.
        doc.UseHasher = False
        write_sheet(doc, data, create=True)
        doc.recompute()
        for make in BODIES.values():
            make(doc, data["params"])
    else:
        doc = App.openDocument(str(FCSTD))
        if doc.UseHasher:
            print("PROBLEM the document has UseHasher on: hand-made features will lose their edges (see create)")
        changed, added, stale = write_sheet(doc, data)
        for line in changed:
            print("changed", line)
        for name in added:
            print("new parameter (nothing uses it yet)", name)
        for name in stale:
            print("PROBLEM the sheet has a parameter the scripts no longer give:", name)
        if not (changed or added):
            print("parameters unchanged")
        return finish(doc, data, save=bool(changed or added))    # an unchanged file is left alone, so git sees no change
    finish(doc, data)


main()
