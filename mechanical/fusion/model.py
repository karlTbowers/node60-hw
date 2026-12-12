"""The enclosure's Fusion model: created once by script, then owned by whoever edits it.

This file runs inside Autodesk Fusion, sent there by mechanical/fusion/bridge.py through Fusion's local MCP
server (Fusion: Preferences > General > API > Fusion MCP Server). bridge.py puts the parameters and the run's
settings in place of DATA and CFG below before sending it.

    create  builds the design from nothing: every value of build/params.json as a user parameter, and three
            components (Tub, NorthPanel, Lid), one body each, whose sketches, planes and features take every
            dimension from those parameters by expression; saves it as CFG["document"]. Run once: it refuses
            when the design exists.
    update  the normal run. Opens the design CFG["document"] in the Fusion folder CFG["project"]/CFG["folder"]
            (or takes it if open; refuses if it has unsaved changes), writes the current parameter values into its
            user parameters and nothing else, lets Fusion recompute, exports STEP and a .f3d archive, and saves a new
            version only if a value changed. Features added by hand in Fusion are not touched.
    scratch a what-if or a test: builds a new design as create does, exports, never saves.

Frame: the enclosure's (origin front-left-bottom outer corner of version 15's 3 mm walls, x east, y north, z up),
in mm. Fusion's own unit inside the API is the centimetre: every coordinate handed to it is divided by 10.

A port of mechanical/freecad/model.py (FreeCAD's, 2026-12-09), feature for feature and under the same names, so
the two can be read side by side. What differs is only how a sketch is placed: Fusion's sketch on its XZ plane
runs z downward and its sketch on YZ has model y across and z down, so every point and dimension goes through
the sketch's own transform, and a sketch dimension is a distance (unsigned): a coordinate below zero gets the
expression -(e), so a parameter change that moves it across zero makes the dimension negative and Fusion fails
loudly instead of leaving the point on the wrong side.
"""
import json
import math

import adsk.core
import adsk.fusion

DATA = __DATA__          # noqa: F821  build/params.json, put in by bridge.py
CFG = __CFG__            # noqa: F821  mode, project, folder, document, step {body: path}, f3d (path or None),
                         # f3d_version (the version last exported), close

VI = adsk.core.ValueInput.createByString
P3 = adsk.core.Point3D.create
CM = 0.1                 # mm to Fusion's internal cm
FEAT = adsk.fusion.FeatureOperations
POS, NEG = adsk.fusion.ExtentDirections.PositiveExtentDirection, adsk.fusion.ExtentDirections.NegativeExtentDirection
HORIZ = adsk.fusion.DimensionOrientations.HorizontalDimensionOrientation
VERT = adsk.fusion.DimensionOrientations.VerticalDimensionOrientation


def fx(expr):
    """FreeCAD's expression (params.name, 1 mm) as Fusion's (name, 1 mm)."""
    return expr.replace("params.", "")


# ---------------------------------------------------------------- sketch helpers
class Sk:
    """A sketch whose every dimension is an expression on the user parameters.

    Coordinates are given as in FreeCAD's model.py:
    plane "XY": parallel to XY at height `at`; (u, v) = model (x, y); its normal is +z.
    plane "XZ": parallel to XZ at model y = `at`; (u, v) = model (x, z); FreeCAD's normal is -y.
    plane "YZ": parallel to YZ at model x = `at`; (u, v) = model (y, z); its normal is +x.
    """
    NORMAL = {"XY": (0, 0, 1), "XZ": (0, -1, 0), "YZ": (1, 0, 0)}     # FreeCAD's, which the directions below follow
    AXES = {"XY": (0, 1), "XZ": (0, 2), "YZ": (1, 2)}                 # model axis of u and of v

    def __init__(self, comp, name, at, p, plane="XY"):
        self.p, self.plane, self.name, self.comp = p, plane, name, comp
        base = {"XY": comp.xYConstructionPlane, "XZ": comp.xZConstructionPlane, "YZ": comp.yZConstructionPlane}[plane]
        ci = comp.constructionPlanes.createInput()
        ci.setByOffset(base, VI(fx(at)))                  # Fusion's XY, XZ, YZ planes all face +z, +y, +x
        cp = comp.constructionPlanes.add(ci)
        cp.name = f"{name}Plane"
        cp.isLightBulbOn = False
        self.at = self.val(at)
        self.s = comp.sketches.add(cp)
        self.s.name = name
        self.s.isComputeDeferred = True
        o = self.s.modelToSketchSpace(P3(0, 0, 0))
        self.map = []                                      # for model axis 0, 1, 2: (sketch axis, sign)
        for a in range(3):
            q = [0, 0, 0]
            q[a] = 1
            d = self.s.modelToSketchSpace(P3(*q))
            d = (d.x - o.x, d.y - o.y)
            self.map.append((0, d[0]) if abs(d[0]) > 0.5 else (1, d[1]))
        self.dims = 0
        self.jitter = 0

    def val(self, expr):
        """The expression's value now, to draw the geometry where the dimensions will hold it."""
        return eval(fx(expr).replace(" mm", ""), {}, dict(self.p)) if expr else 0.0

    def pt(self, u, v):
        """A model point of this sketch in sketch space (cm)."""
        q = [0.0, 0.0, 0.0]
        q[{"XY": 2, "XZ": 1, "YZ": 0}[self.plane]] = self.at
        au, av = self.AXES[self.plane]
        self.jitter += 1                                   # every point drawn k x 0.001 mm off on both axes, so
        q[au], q[av] = u + self.jitter * 1e-3, v + self.jitter * 1e-3     # no two line up as drawn (see dim)
        return self.s.modelToSketchSpace(P3(q[0] * CM, q[1] * CM, q[2] * CM))

    def param(self, dim, expr, name):
        dim.parameter.expression = expr
        dim.parameter.name = f"{self.name}_{name}"
        self.dims += 1

    def dim(self, axis, point, expr, name):
        """Hold a sketch point's model coordinate along `axis` (0 u, 1 v) at `expr`.

        Fusion refuses to add a distance from the sketch origin to a point that lines up, as drawn, with another
        point already held that way ("over constrained"; 2707.1.23, even for two free points), but takes it once
        the dimension exists. So pt() draws every point a little off (see there) and setting the dimension's
        expression puts it where it belongs."""
        model_axis = self.AXES[self.plane][axis]
        sk_axis, _ = self.map[model_axis]
        value = self.val(expr)
        assert abs(value) > 1e-9, f"{self.name} {name}: a coordinate at zero cannot be a distance from the origin"
        e = fx(expr) if value > 0 else f"-({fx(expr)})"
        g = point.geometry
        text = P3(g.x + (0.3 if sk_axis else 0), g.y + (0 if sk_axis else 0.3), 0)
        try:
            d = self.s.sketchDimensions.addDistanceDimension(self.s.originPoint, point, HORIZ if sk_axis == 0 else VERT, text)
        except RuntimeError as err:
            raise RuntimeError(f"{self.name}: dimension {name} = {e} ({value:.3f} mm) at sketch {g.x / CM:.3f}, {g.y / CM:.3f}: {err}") from err
        self.param(d, e, name)

    def closed(self, pts):
        """Lines through the model points (u, v), closed, sharing their end points. Returns the lines."""
        lines = self.s.sketchCurves.sketchLines
        out = [lines.addByTwoPoints(self.pt(*pts[0]), self.pt(*pts[1]))]
        for q in pts[2:]:
            out.append(lines.addByTwoPoints(out[-1].endSketchPoint, self.pt(*q)))
        out.append(lines.addByTwoPoints(out[-1].endSketchPoint, out[0].startSketchPoint))
        return out

    def rect(self, name, x0, x1, y0, y1):
        X0, X1, Y0, Y1 = (self.val(e) for e in (x0, x1, y0, y1))
        ls = self.closed([(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)])
        gc = self.s.geometricConstraints
        for k, line in enumerate(ls):
            # model u runs along one sketch axis; a line along u is horizontal there if u maps to sketch x
            along_u = k % 2 == 0
            on_sketch_x = self.map[self.AXES[self.plane][0 if along_u else 1]][0] == 0
            (gc.addHorizontal if on_sketch_x else gc.addVertical)(line)
        self.dim(0, ls[0].startSketchPoint, x0, f"{name}_x0")
        self.dim(1, ls[0].startSketchPoint, y0, f"{name}_y0")
        self.dim(0, ls[2].startSketchPoint, x1, f"{name}_x1")
        self.dim(1, ls[2].startSketchPoint, y1, f"{name}_y1")

    def rrect(self, name, x0, x1, y0, y1, r_lo, r_hi):
        """A rectangle with rounded corners: radius r_lo on the two at y0, r_hi on the two at y1. Each arc held by
        its centre and radius, the four sides tangent to the arcs at both ends."""
        X0, X1, Y0, Y1, RL, RH = (self.val(e) for e in (x0, x1, y0, y1, r_lo, r_hi))
        cs = [((X0 + RL, Y0 + RL), 180, RL, (f"({x0} + {r_lo})", f"({y0} + {r_lo})"), r_lo),
              ((X1 - RL, Y0 + RL), 270, RL, (f"({x1} - {r_lo})", f"({y0} + {r_lo})"), r_lo),
              ((X1 - RH, Y1 - RH), 0, RH, (f"({x1} - {r_hi})", f"({y1} - {r_hi})"), r_hi),
              ((X0 + RH, Y1 - RH), 90, RH, (f"({x0} + {r_hi})", f"({y1} - {r_hi})"), r_hi)]
        arcs, ends = [], []
        for k, ((cx, cy), a0, r, (ex, ey), er) in enumerate(cs):
            at = lambda deg: (cx + r * math.cos(math.radians(deg)), cy + r * math.sin(math.radians(deg)))   # noqa: E731
            a = self.s.sketchCurves.sketchArcs.addByThreePoints(self.pt(*at(a0)), self.pt(*at(a0 + 45)), self.pt(*at(a0 + 90)))
            sp = self.pt(*at(a0))
            first = a.startSketchPoint if a.startSketchPoint.geometry.distanceTo(sp) < a.endSketchPoint.geometry.distanceTo(sp) else a.endSketchPoint
            last = a.endSketchPoint if first == a.startSketchPoint else a.startSketchPoint
            d = self.s.sketchDimensions.addRadialDimension(a, self.pt(cx + r, cy + r))
            self.param(d, fx(er), f"{name}_r{k}")
            self.dim(0, a.centerSketchPoint, ex, f"{name}_cx{k}")
            self.dim(1, a.centerSketchPoint, ey, f"{name}_cy{k}")
            arcs.append(a)
            ends.append((first, last))
        gc = self.s.geometricConstraints
        for k in range(4):                      # a line from each arc's end to the next arc's start, tangent at both
            n = (k + 1) % 4
            line = self.s.sketchCurves.sketchLines.addByTwoPoints(ends[k][1], ends[n][0])
            gc.addTangent(line, arcs[k])
            gc.addTangent(line, arcs[n])

    def poly(self, name, pts):
        """A closed polygon, every corner held at its (u, v) expressions."""
        ls = self.closed([(self.val(a), self.val(b)) for a, b in pts])
        for k, (a, b) in enumerate(pts):
            self.dim(0, ls[k].startSketchPoint, a, f"{name}_x{k}")
            self.dim(1, ls[k].startSketchPoint, b, f"{name}_y{k}")

    def circle(self, name, x, y, d):
        c = self.s.sketchCurves.sketchCircles.addByCenterRadius(self.pt(self.val(x), self.val(y)), self.val(d) / 2 * CM)
        g = c.centerSketchPoint.geometry
        dd = self.s.sketchDimensions.addDiameterDimension(c, P3(g.x + self.val(d) * CM, g.y + self.val(d) * CM, 0))
        self.param(dd, fx(d), f"{name}_d")
        self.dim(0, c.centerSketchPoint, x, f"{name}_x")
        self.dim(1, c.centerSketchPoint, y, f"{name}_y")


def direction(sketch, along):
    """Fusion's extent direction for the model vector `along`: its positive side is the sketch's normal."""
    o = sketch.s.sketchToModelSpace(P3(0, 0, 0))
    z = sketch.s.sketchToModelSpace(P3(0, 0, 1))
    n = (z.x - o.x, z.y - o.y, z.z - o.z)
    return POS if sum(a * b for a, b in zip(n, along)) > 0 else NEG


def feature(body, kind, name, sketch, length=None, Type=None, Reversed=False):
    """FreeCAD's Pad (along the sketch's normal) or Pocket (against it); Reversed flips; Type THROUGH: through all.
    `body` is a holder {"comp", "body"}: the first Pad makes the body."""
    sketch.s.isComputeDeferred = False
    assert sketch.s.isFullyConstrained, f"{sketch.name} is not fully constrained"
    nrm = Sk.NORMAL[sketch.plane]
    sign = (1 if kind == "Pad" else -1) * (-1 if Reversed else 1)
    along = tuple(sign * c for c in nrm)
    profs = adsk.core.ObjectCollection.create()
    for pr in sketch.s.profiles:
        profs.add(pr)
    op = FEAT.CutFeatureOperation if kind == "Pocket" else (FEAT.JoinFeatureOperation if body["body"] else FEAT.NewBodyFeatureOperation)
    ext = body["comp"].features.extrudeFeatures
    inp = ext.createInput(profs, op)
    way = direction(sketch, along)
    if Type == THROUGH:
        extent = adsk.fusion.ThroughAllExtentDefinition.create()
        extent.isPositiveDirection = way == POS              # a through-all cut takes its side from here, not below
    else:
        extent = adsk.fusion.DistanceExtentDefinition.create(VI(fx(length)))
    inp.setOneSideExtent(extent, way)
    if body["body"]:
        inp.participantBodies = [body["body"]]
    f = ext.add(inp)
    f.name = name
    sketch.s.isVisible = False
    if not body["body"]:
        body["body"] = f.bodies.item(0)
        body["body"].name = body["comp"].name
    return f


# ---------------------------------------------------------------- shared expressions (as FreeCAD's model.py)
X, Y, W, R = "params.outside_x", "params.outside_y", "params.wall", "params.rim"
SEAT = "(params.low_z - params.lid_t)"            # wall top under the low lid
HI = "(params.front_z - params.lid_t)"            # wall top under the band
HIH = "(params.hood_z - params.lid_t)"            # north panel's top under the hood
BY = "(params.front_y1 - params.riser_t)"         # the band's riser is y BY to front_y1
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
THROUGH = 1


def connector(body, p, refs, key, y_out, y_in, out_reversed):
    """Each wall connector's panel cutout with its two flange-screw holes, through the whole wall, with the
    inside corner radii a cutter can make there (the slot's as Amphenol's drawing, the rest cutout_small_r).
    y_out: the wall's outside face; y_in: its inside face."""
    z = f"params.{key}_z"
    a, b, c = (f"({z} - params.{key}_near)", f"({z} - params.{key}_near + params.{key}_full)",
               f"({z} - params.{key}_near + params.{key}_total)")
    s = Sk(body["comp"], f"CutoutSlotSketch_{key}", y_in if out_reversed else y_out, p, "XZ")
    for ref in refs:
        s.rrect(ref, f"params.{ref}_x - params.{key}_w / 2", f"params.{ref}_x + params.{key}_w / 2", a, b,
                f"params.{key}_corner", f"params.{key}_corner_hi")
        for sx, t in (("-", "w"), ("+", "e")):
            s.circle(f"{ref}_screw_{t}", f"params.{ref}_x {sx} params.{key}_holes / 2", z, f"params.{key}_hole_d")
    feature(body, "Pocket", "CutoutSlots", s, Type=THROUGH)
    s = Sk(body["comp"], f"CutoutTabSketch_{key}", y_in if out_reversed else y_out, p, "XZ")
    for ref in refs:
        s.rrect(ref, f"params.{ref}_x - params.{key}_tab / 2", f"params.{ref}_x + params.{key}_tab / 2", f"({b} - 1 mm)", c,
                "params.cutout_small_r", "params.cutout_small_r")       # starts 1 mm inside the slot, so the two join
    feature(body, "Pocket", "CutoutTabs", s, Type=THROUGH)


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
    s = Sk(body["comp"], f"{name}Sketch", at, p, plane)
    for n, a, b in where:
        s.circle(n, a, b, d)
    return feature(body, "Pocket", name, s, length, **props)


def upright_radius(body, name, radius, zmax, corners):
    """Round the body's upright edges that stand at the given (x, y) corners (mm) and end below zmax."""
    edges = adsk.core.ObjectCollection.create()
    for e in body["body"].edges:
        if e.geometry.curveType != adsk.core.Curve3DTypes.Line3DCurveType:
            continue
        a, b = e.startVertex.geometry, e.endVertex.geometry
        a, b = (a.x / CM, a.y / CM, a.z / CM), (b.x / CM, b.y / CM, b.z / CM)
        if abs(a[0] - b[0]) < 1e-6 and abs(a[1] - b[1]) < 1e-6 and abs(a[2] - b[2]) > 1e-6 and max(a[2], b[2]) < zmax \
                and any(abs(a[0] - u) < 1e-6 and abs(a[1] - v) < 1e-6 for u, v in corners):
            edges.add(e)
    assert edges.count == len(corners), f"{name}: {edges.count} edges for {len(corners)} corners"
    fl = body["comp"].features.filletFeatures
    inp = fl.createInput()
    inp.edgeSetInputs.addConstantRadiusEdgeSet(edges, VI(fx(radius)), False)
    f = fl.add(inp)
    f.name = name
    return f


def new_body(root, name):
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    occ.component.name = name
    return {"comp": occ.component, "body": None, "occ": occ}


# ---------------------------------------------------------------- the tub
def create_tub(root, p):
    body = new_body(root, "Tub")
    c = body["comp"]
    s = Sk(c, "BlockSketch", FZ, p)
    s.rect("block", NR, XR, YF, YN)
    feature(body, "Pad", "Block", s, f"{HI} - {FZ}")
    s = Sk(c, "LowTopSketch", HI, p)                        # north of the band the walls stop under the low lid
    s.rect("low", f"{NR} - 1 mm", f"{XR} + 1 mm", A, f"{YN} + 1 mm")
    feature(body, "Pocket", "LowTop", s, f"{HI} - {SEAT}")
    s = Sk(c, "CavitySketch", HI, p)                        # version 15's inside, open to the north
    s.rect("cavity", W, f"({X} - {W})", W, f"{YN} + 1 mm")
    feature(body, "Pocket", "Cavity", s, f"{HI} - {W}")
    connector(body, p, OUTPUTS, "at13", YF, W, False)
    holes(body, p, "LidThreadsHigh", HI, lid_screws("hi"), "params.tap_d", "params.thread")
    holes(body, p, "LidThreadsLow", SEAT, lid_screws("low"), "params.tap_d", "params.thread")
    holes(body, p, "PanelThreads", YN, panel_screws(), "params.tap_d", "params.thread", "XZ", Reversed=True)
    for name, x0, length in (("SlopeWest", NR, f"{R} + {W}"), ("SlopeEast", f"({X} - {W})", f"{W} + {R}")):
        s = Sk(c, f"{name}Sketch", x0, p, "YZ")           # the side wall slopes down north of the band
        s.poly("slope", wedge(A, "+", RS))
        feature(body, "Pad", name, s, length)
    # The cavity's two front corners (its other two are at the north panel); the board's corners are rounded for it.
    upright_radius(body, "CavityRadius", "params.cavity_r", 1e9,
                   [(p["wall"], p["wall"]), (p["outside_x"] - p["wall"], p["wall"])])
    return body


# ---------------------------------------------------------------- the north panel
def create_panel(root, p):
    body = new_body(root, "NorthPanel")
    c = body["comp"]
    s = Sk(c, "PlateSketch", FZ, p)
    s.rect("plate", NR, XR, YN, YNO)
    feature(body, "Pad", "Plate", s, f"{SEAT} - {FZ}")
    s = Sk(c, "TallSketch", SEAT, p)                        # under the hood it stands to the hood's cap
    s.rect("tall", "params.hood_x0", "params.hood_x1", YN, YNO)
    feature(body, "Pad", "Tall", s, f"{HIH} - {SEAT}")
    connector(body, p, T1S, "atm13", YNO, YN, True)
    holes(body, p, "ScrewHoles", YN, panel_screws(), "params.clear_d", None, "XZ", Type=THROUGH)
    holes(body, p, "LidThreadsLow", SEAT, lid_screws("panel_low"), "params.tap_d", "params.thread")
    holes(body, p, "LidThreadsHigh", HIH, lid_screws("panel_hi"), "params.tap_d", "params.thread")
    s = Sk(c, "SlopeSketch", YN, p, "XZ")                   # the tall section slopes down either side of the hood
    s.poly("west", wedge("params.hood_x0", "-", RH))
    s.poly("east", wedge("params.hood_x1", "+", RH))
    feature(body, "Pad", "Slopes", s, "params.north_wall_t", Reversed=True)
    return body


# ---------------------------------------------------------------- the lid
def create_lid(root, p):
    body = new_body(root, "Lid")
    c = body["comp"]
    s = Sk(c, "LowPlateSketch", SEAT, p)
    s.rect("plate", NR, XR, YF, YNO)
    feature(body, "Pad", "LowPlate", s, "params.lid_t")

    # Raised front band: a block the full width, hollowed from below; what stays is the cap and the
    # riser on its north edge. Its other three sides are the tub's walls.
    s = Sk(c, "FrontBandSketch", SEAT, p)
    s.rect("band", NR, XR, YF, "params.front_y1")
    feature(body, "Pad", "FrontBand", s, "params.front_z - params.low_z + params.lid_t")
    s = Sk(c, "FrontBandInsideSketch", HI, p)
    s.rect("inside", f"{NR} - 1 mm", f"{XR} + 1 mm", f"{YF} - 1 mm", BY)
    feature(body, "Pocket", "FrontBandInside", s, "params.front_z - params.low_z")

    # T1S hood: the same, with risers on its west, south and east edges; its north side is the north panel.
    s = Sk(c, "HoodSketch", SEAT, p)
    s.rect("hood", "params.hood_x0", "params.hood_x1", "params.hood_y0", YNO)
    feature(body, "Pad", "Hood", s, "params.hood_z - params.low_z + params.lid_t")
    s = Sk(c, "HoodInsideSketch", HIH, p)
    s.rect("inside", HX0, HX1, "(params.hood_y0 + params.riser_t)", f"{YNO} + 1 mm")
    feature(body, "Pocket", "HoodInside", s, "params.hood_z - params.low_z")

    # Screw bosses under the low plate: four per receptacle, on its screw square.
    s = Sk(c, "BossSketch", SEAT, p)
    for ref in RECEPTACLES:
        for sx, tx in (("-", "w"), ("+", "e")):
            for sy, ty in (("-", "s"), ("+", "n")):
                s.circle(f"{ref}_{ty}{tx}", f"params.{ref}_x {sx} params.rec_square / 2",
                         f"params.{ref}_y {sy} params.rec_square / 2", "params.boss_d")
    feature(body, "Pad", "Bosses", s, "params.boss_h", Reversed=True)

    # Locating lip: inside the two side walls north of the band, and inside the north panel either
    # side of the hood. Under the band and the hood the connectors leave no room for one.
    lt = "params.lip_t"
    s = Sk(c, "LipSidesSketch", SEAT, p)
    s.rect("west", W, f"({W} + {lt})", f"({BY} + 2 * {W})", f"({YN} - {lt})")
    s.rect("east", f"({X} - {W} - {lt})", f"({X} - {W})", f"({BY} + 2 * {W})", f"({YN} - {lt})")
    feature(body, "Pad", "LipSides", s, "params.lip_h", Reversed=True)
    s = Sk(c, "LipNorthSketch", SEAT, p)
    s.rect("west", W, "(params.hood_x0 - 1 mm)", f"({YN} - {lt})", YN)
    s.rect("east", "(params.hood_x1 + 1 mm)", f"({X} - {W})", f"({YN} - {lt})", YN)
    feature(body, "Pad", "LipNorth", s, "params.lip_h", Reversed=True)

    # Gasket groove over the middle of the 3 mm wall, on each level run of the joint.
    g0, g1 = f"(({W} - params.groove_w) / 2)", f"(({W} + params.groove_w) / 2)"
    for name, at, rects in (
            ("GrooveLowSides", SEAT, [("west", g0, g1, "params.front_y1", f"({Y} - {g0})"),
                                      ("east", f"({X} - {g1})", f"({X} - {g0})", "params.front_y1", f"({Y} - {g0})")]),
            ("GrooveLowNorth", SEAT, [("west", g1, "params.hood_x0", f"({Y} - {g1})", f"({Y} - {g0})"),
                                      ("east", "params.hood_x1", f"({X} - {g1})", f"({Y} - {g1})", f"({Y} - {g0})")]),
            ("GrooveFront", HI, [("front", g0, f"({X} - {g0})", g0, g1)]),
            ("GrooveBandSides", HI, [("west", g0, g1, g1, A), ("east", f"({X} - {g1})", f"({X} - {g0})", g1, A)]),
            ("GrooveHood", HIH, [("hood", "params.hood_x0", "params.hood_x1", f"({Y} - {g1})", f"({Y} - {g0})")])):
        s = Sk(c, f"{name}Sketch", at, p)
        for r in rects:
            s.rect(*r)
        feature(body, "Pocket", name, s, "params.groove_d", Reversed=True)

    s = Sk(c, "ReceptacleHoleSketch", "params.low_z", p)
    for ref in RECEPTACLES:
        s.circle(ref, f"params.{ref}_x", f"params.{ref}_y", "params.rec_d")
    feature(body, "Pocket", "ReceptacleHoles", s, Type=THROUGH)
    every = [t for level in ("hi", "low", "panel_low", "panel_hi") for t in lid_screws(level)]
    holes(body, p, "ScrewHoles", "params.front_z", every, "params.clear_d", None, Type=THROUGH)

    # Sloped shoulders (see FreeCAD's model.py for the reasoning).
    TOP, LOW, C = "params.front_z", "params.low_z", "params.edge_chamfer"
    hx0, hx1 = "params.hood_x0", "params.hood_x1"
    ys, yn = f"({YN} - {W} - {HP})", f"({YN} - {W})"            # the hood blocks' hips run from ys up to yn
    sides = (("West", NR, NR, g0), ("East", f"({X} - 2 * {W} - {HP})", f"({X} - {W})", f"({X} - {g1})"))
    for name, x_block, x_wall, x_groove in sides:
        s = Sk(c, f"SlopeBlock{name}Sketch", x_block, p, "YZ")
        s.poly("block", strip(A, "+", RS))
        feature(body, "Pad", f"SlopeBlock{name}", s, f"{R} + 2 * {W} + {HP}")
    s = Sk(c, "SlopeBlockHoodSketch", ys, p, "XZ")
    s.poly("west", strip(hx0, "-", RH))
    s.poly("east", strip(hx1, "+", RH))
    feature(body, "Pad", "SlopeBlockHood", s, f"{W} + {HP} + params.north_wall_t", Reversed=True)
    s = Sk(c, "HipSidesSketch", A, p, "XZ")                  # the side blocks slope away toward the middle
    for name, e, d in (("west", f"(2 * {W})", "+"), ("east", f"({X} - 2 * {W})", "-")):
        s.poly(name, [(e, TOP), (f"({e} {d} {HP})", LOW), (f"({e} {d} {HP})", f"({TOP} + 1 mm)"), (e, f"({TOP} + 1 mm)")])
    feature(body, "Pocket", "HipSides", s, RS)
    for name, x in (("West", f"({hx0} - {RH})"), ("East", hx1)):  # the hood blocks slope away toward the south
        s = Sk(c, f"HipHood{name}Sketch", x, p, "YZ")
        s.poly("hip", [(ys, LOW), (ys, f"({TOP} + 1 mm)"), (yn, f"({TOP} + 1 mm)"), (yn, TOP)])
        feature(body, "Pocket", f"HipHood{name}", s, RH, Reversed=True)
    for name, x_block, x_wall, x_groove in sides:               # the side walls' slopes, and their high seat under the riser
        s = Sk(c, f"SlopeSeat{name}Sketch", x_wall, p, "YZ")
        s.poly("seat", wedge(A, "+", RS))
        feature(body, "Pocket", f"SlopeSeat{name}", s, f"{W} + {R}", Reversed=True)
    s = Sk(c, "BandSeatSketch", HI, p)
    s.rect("west", f"{NR} - 1 mm", W, BY, A)
    s.rect("east", f"({X} - {W})", f"{XR} + 1 mm", BY, A)
    feature(body, "Pocket", "BandSeat", s, f"{HI} - {SEAT}")
    s = Sk(c, "SlopeSeatHoodSketch", YN, p, "XZ")            # the north panel's slopes, and its tall section's ends
    s.poly("west", wedge(hx0, "-", RH))
    s.poly("east", wedge(hx1, "+", RH))
    feature(body, "Pocket", "SlopeSeatHood", s, "params.north_wall_t")
    s = Sk(c, "HoodSeatSketch", HIH, p)
    s.rect("west", hx0, HX0, YN, f"{YNO} + 1 mm")
    s.rect("east", HX1, hx1, YN, f"{YNO} + 1 mm")
    feature(body, "Pocket", "HoodSeat", s, f"{HIH} - {SEAT}")
    for name, x_block, x_wall, x_groove in sides:
        s = Sk(c, f"SlopeGroove{name}Sketch", x_groove, p, "YZ")
        s.poly("groove", groove(A, "+", RS))
        feature(body, "Pocket", f"SlopeGroove{name}", s, "params.groove_w", Reversed=True)
    s = Sk(c, "SlopeGrooveHoodSketch", f"({Y} - {g1})", p, "XZ")
    s.poly("west", groove(hx0, "-", RH))
    s.poly("east", groove(hx1, "+", RH))
    feature(body, "Pocket", "SlopeGrooveHood", s, "params.groove_w")
    s = Sk(c, "ChamferBandSketch", f"(2 * {W})", p, "YZ")    # top edges: the band's north edge, the hood's south and sides
    s.poly("edge", [(f"({A} - {C})", TOP), (A, TOP), (A, f"({TOP} - {C})")])
    feature(body, "Pocket", "ChamferBand", s, f"{X} - 4 * {W}", Reversed=True)
    s = Sk(c, "ChamferHoodSouthSketch", hx0, p, "YZ")
    s.poly("edge", [("params.hood_y0", f"({TOP} - {C})"), ("params.hood_y0", TOP), (f"(params.hood_y0 + {C})", TOP)])
    feature(body, "Pocket", "ChamferHoodSouth", s, f"{hx1} - {hx0}", Reversed=True)
    s = Sk(c, "ChamferHoodSidesSketch", "params.hood_y0", p, "XZ")
    s.poly("west", [(hx0, f"({TOP} - {C})"), (hx0, TOP), (f"({hx0} + {C})", TOP)])
    s.poly("east", [(hx1, f"({TOP} - {C})"), (hx1, TOP), (f"({hx1} - {C})", TOP)])
    feature(body, "Pocket", "ChamferHoodSides", s, f"{yn} - params.hood_y0")

    # Inside corner radius: the hood's two inside corners (its other two are at the north panel).
    upright_radius(body, "HoodInsideRadius", "params.inside_r", p["hood_z"] - p["lid_t"] + 0.01,
                   [(p["hood_x0"] + p["riser_t"], p["hood_y0"] + p["riser_t"]), (p["hood_x1"] - p["riser_t"], p["hood_y0"] + p["riser_t"])])
    return body


BODIES = {"Tub": create_tub, "NorthPanel": create_panel, "Lid": create_lid}


# ---------------------------------------------------------------- parameters, checks, export
def write_params(design, data, create=False):
    """Put the parameter values into the design's user parameters. Returns (changed, added, stale) names."""
    up = design.userParameters
    have = {up.item(i).name for i in range(up.count)}
    changed, added = [], []
    for name, value in data["params"].items():
        new = f"{value:.6f}".rstrip("0").rstrip(".") + " mm"
        q = up.itemByName(name)
        if q is None:
            up.add(name, VI(new), "mm", "mechanical/params.py")
            added.append(name)
        elif q.expression != new:
            changed.append(f"{name}: {q.expression} -> {new}")
            q.expression = new
    stale = [n for n in have if n not in data["params"] and n != "source"]
    return changed, added, stale


def problems(design):
    out = []
    tl = design.timeline
    for i in range(tl.count):
        it = tl.item(i)
        if it.healthState != adsk.fusion.FeatureHealthStates.HealthyFeatureHealthState:
            out.append(f"{it.name}: {it.errorOrWarningMessage}")
    root = design.rootComponent
    for name in BODIES:
        occ = root.occurrences.itemByName(f"{name}:1")
        comp = occ.component if occ else None
        bodies = comp.bRepBodies if comp else []
        if not comp or bodies.count != 1 or not bodies.item(0).isSolid:
            out.append(f"{name}: {bodies.count if comp else 'no component'} bodies")
    return out


def report(design):
    root = design.rootComponent
    for name in BODIES:
        comp = root.occurrences.itemByName(f"{name}:1").component
        b = comp.bRepBodies.item(0)
        bb = b.boundingBox
        props = b.physicalProperties
        print(f"{name.lower()}: volume {props.volume * 1000:.3f} mm3, box {(bb.maxPoint.x - bb.minPoint.x) / CM:.3f} x "
              f"{(bb.maxPoint.y - bb.minPoint.y) / CM:.3f} x {(bb.maxPoint.z - bb.minPoint.z) / CM:.3f}, "
              f"z {bb.minPoint.z / CM:.3f} to {bb.maxPoint.z / CM:.3f}, {comp.features.count} features")


def export(design, doc):
    """STEP for each body; the .f3d archive only when the design's saved version is not the one last exported
    (CFG["f3d_version"]): Fusion writes a different archive on every export, even of an unchanged design."""
    em = design.exportManager
    root = design.rootComponent
    for name, path in CFG["step"].items():
        comp = root.occurrences.itemByName(f"{name}:1").component
        em.execute(em.createSTEPExportOptions(path, comp))
        print("exported", name, path)
    if CFG.get("f3d"):
        version = doc.dataFile.versionNumber
        if version != CFG.get("f3d_version"):
            em.execute(em.createFusionArchiveExportOptions(CFG["f3d"]))
            print("exported", CFG["f3d"])
        print(f"f3d version {version}")


def folder_of(app):
    """The Fusion folder that holds the design (CFG project, then CFG folder under its root)."""
    projects = [q for q in app.data.dataProjects if q.name == CFG["project"]]
    assert projects, f"no Fusion project named {CFG['project']}"
    root = projects[0].rootFolder
    f = root.dataFolders.itemByName(CFG["folder"])
    return f, root


def find_document(app):
    """The design, open already or opened from its folder."""
    for d in app.documents:
        if d.isSaved and d.dataFile and d.dataFile.name == CFG["document"] and d.dataFile.parentFolder.name == CFG["folder"]:
            d.activate()
            return d
    folder, _ = folder_of(app)
    assert folder, f"no folder {CFG['folder']} in the Fusion project {CFG['project']}: run build.py --create first"
    files = [f for f in folder.dataFiles if f.name == CFG["document"]]
    assert files, f"no design {CFG['document']} in {CFG['project']}/{CFG['folder']}: run build.py --create first"
    return app.documents.open(files[0], True)


def build_new(app):
    doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    design = adsk.fusion.Design.cast(app.activeProduct)
    design.designType = adsk.fusion.DesignTypes.ParametricDesignType
    design.fusionUnitsManager.distanceDisplayUnits = adsk.fusion.DistanceUnits.MillimeterDistanceUnits
    write_params(design, DATA, create=True)
    root = design.rootComponent
    for make in BODIES.values():
        make(root, DATA["params"])
    return doc, design


def run(_context: str):
    app = adsk.core.Application.get()
    mode, save = CFG["mode"], None
    if mode == "create":                               # the design itself, once
        folder, root = folder_of(app)
        if folder and any(f.name == CFG["document"] for f in folder.dataFiles):
            raise RuntimeError(f"{CFG['project']}/{CFG['folder']}/{CFG['document']} exists: it is edited by hand, so it "
                               "is never rebuilt. Use update.")
        doc, design = build_new(app)
        save = lambda: doc.saveAs(CFG["document"], folder or root.dataFolders.add(CFG["folder"]),   # noqa: E731
                                  "Built by mechanical/fusion/model.py from build/params.json", "")
        print("created the design")
    elif mode == "scratch":                            # a what-if or a test: a new design, never saved
        doc, design = build_new(app)
        print(f"built a scratch design ({doc.name}), not saved")
    else:                                              # update
        doc = find_document(app)
        if doc.isModified:
            raise RuntimeError(f"{CFG['document']} has unsaved changes in Fusion: save or discard them first, so this "
                               "run saves only the parameters")
        design = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType"))
        changed, added, stale = write_params(design, DATA)
        for line in changed:
            print("changed", line)
        for name in added:
            print("new parameter (nothing uses it yet)", name)
        for name in stale:
            print("PROBLEM the design has a parameter the scripts no longer give:", name)
        if not (changed or added):
            print("parameters unchanged")
        if changed or added:                           # an unchanged design is not recomputed (that alone marks it
            design.computeAll()                        # modified) and gets no new version
            save = lambda: doc.save("Parameters from mechanical/params.py: " + "; ".join(changed + added)[:900])   # noqa: E731
    bad = problems(design)
    for b in bad:
        print("PROBLEM", b)
    if bad:
        raise RuntimeError("the model did not build cleanly: " + "; ".join(bad))
    report(design)
    if save:
        save()
        print(f"saved {CFG['project']}/{CFG['folder']}/{CFG['document']}, version {doc.dataFile.versionNumber}")
    export(design, doc)
    if CFG.get("close"):
        doc.close(False)
