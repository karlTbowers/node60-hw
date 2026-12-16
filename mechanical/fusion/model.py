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
    rebuild only on the user's word for a change that is more than parameters (2026-12-12: the gasket groove).
            Opens the design as update does and refuses if anything in it was made by hand: every feature and
            sketch of Tub, NorthPanel and Lid must be one the previous model.py makes (CFG["known"], listed by
            build.py from a scratch build of that version), and the timeline may hold nothing else but the
            board's link. Then deletes the three components, builds them again, and saves a new version; the
            board's link stays. The version before stays in Fusion's version history.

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

    def scurve(self, name, xw, xe, yn, yt, xl, yb, r2):
        """A side block's outline (2026-12-15), mirrored for the east block: from (xw, yn) along yn to the block's
        inner face xe, down it to yt, then one S-curve with no corner, a convex arc and a concave arc of radius r2,
        tangent to each other, ending vertical on the ledge's inside face xl at yb; back to xw 1 mm below yb (that
        corner lies in the ledge). Held by the arcs' tangency, not by their centres: the dimensions are the straight
        sides' places, yt, yb and r2, and the convex radius follows. Points are drawn where the geometry falls
        (from the same numbers, see joint-study/seal.py's block_curve) so the solver keeps the S, not another
        branch."""
        XW, XE, YN, YT, XL, YB, R2 = (self.val(e) for e in (xw, xe, yn, yt, xl, yb, r2))
        dxv, dyv = abs(XE - XL), YT - YB
        R1 = (dxv * dxv + dyv * dyv) / (2 * dxv) - R2
        sg = 1 if XE > XL else -1                         # +1 west block (inner face east of the ledge), -1 east
        c1, c2 = (XE - sg * R1, YT), (XL + sg * R2, YB)
        L = math.dist(c1, c2)
        tp = (c1[0] + (c2[0] - c1[0]) * R1 / L, c1[1] + (c2[1] - c1[1]) * R1 / L)
        on = lambda c, r, a: (c[0] + r * math.cos(a), c[1] + r * math.sin(a))      # noqa: E731
        a1 = math.atan2(tp[1] - c1[1], tp[0] - c1[0])
        a1s = 0.0 if sg == 1 else math.pi
        a2 = math.atan2(tp[1] - c2[1], tp[0] - c2[0])
        a2e = math.pi if sg == 1 else 0.0
        mid = lambda a, b: (a + b) / 2 if abs(a - b) <= math.pi else (a + b) / 2 + math.pi   # noqa: E731
        lines, arcs, gc = self.s.sketchCurves.sketchLines, self.s.sketchCurves.sketchArcs, self.s.geometricConstraints
        top = lines.addByTwoPoints(self.pt(XW, YN), self.pt(XE, YN))
        face = lines.addByTwoPoints(top.endSketchPoint, self.pt(XE, YT))
        arc1 = arcs.addByThreePoints(face.endSketchPoint, self.pt(*on(c1, R1, mid(a1s, a1))), self.pt(*tp))
        end1 = arc1.endSketchPoint if arc1.endSketchPoint.geometry.distanceTo(self.pt(*tp)) < arc1.startSketchPoint.geometry.distanceTo(self.pt(*tp)) else arc1.startSketchPoint
        arc2 = arcs.addByThreePoints(end1, self.pt(*on(c2, R2, mid(a2, a2e))), self.pt(XL, YB))
        e2 = self.pt(XL, YB)
        end2 = arc2.endSketchPoint if arc2.endSketchPoint.geometry.distanceTo(e2) < arc2.startSketchPoint.geometry.distanceTo(e2) else arc2.startSketchPoint
        drop = lines.addByTwoPoints(end2, self.pt(XL, YB - 1))
        foot = lines.addByTwoPoints(drop.endSketchPoint, self.pt(XW, YB - 1))
        back = lines.addByTwoPoints(foot.endSketchPoint, top.startSketchPoint)
        for ln, du, dv in ((top, 1, 0), (face, 0, 1), (drop, 0, 1), (foot, 1, 0), (back, 0, 1)):
            self.hv(ln, du, dv)
        gc.addTangent(face, arc1)
        gc.addTangent(arc1, arc2)
        gc.addTangent(arc2, drop)
        self.dim(0, top.startSketchPoint, xw, f"{name}_xw")
        self.dim(1, top.startSketchPoint, yn, f"{name}_yn")
        self.dim(0, top.endSketchPoint, xe, f"{name}_xe")
        self.dim(1, face.endSketchPoint, yt, f"{name}_yt")
        self.dim(0, drop.startSketchPoint, xl, f"{name}_xl")
        self.dim(1, drop.startSketchPoint, yb, f"{name}_yb")
        self.dim(1, drop.endSketchPoint, f"({yb} - 1 mm)", f"{name}_yd")
        d = self.s.sketchDimensions.addRadialDimension(arc2, self.pt(*on(c2, R2 + 1, mid(a2, a2e))))
        self.param(d, fx(r2), f"{name}_r2")

    def hv(self, line, du, dv):
        """Hold a line that runs along model u (dv == 0) or v (du == 0) level with that axis."""
        on_sketch_x = self.map[self.AXES[self.plane][0 if dv == 0 else 1]][0] == 0
        gc = self.s.geometricConstraints
        (gc.addHorizontal if on_sketch_x else gc.addVertical)(line)

    def filleted(self, name, pts, fillets, safe=False):
        """A closed polygon through the model points pts [(u, v) expressions] whose corners k in `fillets` are
        rounded: fillets[k] = (radius, axis, centre[, other]), the round's centre held at `centre` along model axis
        `axis` (0 u, 1 v), and at `other` along the other axis if given (where tangency alone leaves it free, as on
        a line between two rounds), and its radius at `radius`; tangency places the rest. The other corners are held where pts say.
        A line from a rounded corner that runs along u or v is held level with it. safe: a corner that lines up with
        the one before it has its other coordinate held first (two-piece/model_liquid.py's poly() says why)."""
        vals = [(self.val(a), self.val(b)) for a, b in pts]
        ls = self.closed(vals)
        n = len(pts)
        for j in range(n):                      # line j runs from corner j to corner j + 1
            (u0, v0), (u1, v1) = vals[j], vals[(j + 1) % n]
            if (j in fillets or (j + 1) % n in fillets) and (abs(u1 - u0) < 1e-9 or abs(v1 - v0) < 1e-9):
                self.hv(ls[j], u1 - u0, v1 - v0)
        arcs = self.s.sketchCurves.sketchArcs
        for k, (radius, axis, centre, *other) in sorted(fillets.items()):
            before, after = ls[k - 1], ls[k]
            def near(line, frac):
                a, b = line.startSketchPoint.geometry, line.endSketchPoint.geometry
                return P3(a.x + (b.x - a.x) * frac, a.y + (b.y - a.y) * frac, 0)
            a = arcs.addFillet(before, near(before, 0.9), after, near(after, 0.1), self.val(radius) * CM)
            g = a.centerSketchPoint.geometry
            d = self.s.sketchDimensions.addRadialDimension(a, P3(g.x + 0.2, g.y + 0.2, 0))
            self.param(d, fx(radius), f"{name}_r{k}")
            self.dim(axis, a.centerSketchPoint, centre, f"{name}_c{k}")
            if other:
                self.dim(1 - axis, a.centerSketchPoint, other[0], f"{name}_d{k}")
        for k, (a, b) in enumerate(pts):
            if k not in fillets:
                lined_up = safe and any(abs(vals[k][0] - vals[q % n][0]) < 1e-6 for q in (k - 1, k + 1))
                for axis in ((1, 0) if lined_up else (0, 1)):
                    self.dim(axis, ls[k].startSketchPoint, (a, b)[axis], f"{name}_{'xy'[axis]}{k}")

    def sector(self, name, cx, cy, r_in, r_out, quadrant):
        """A quarter of a ring about (cx, cy): radii r_in to r_out, from 90 x quadrant degrees to 90 more
        (counted from model +u toward +v). Both arcs share the centre; the two ends run through it."""
        CX, CY, RI, RO = (self.val(e) for e in (cx, cy, r_in, r_out))
        a0 = 90 * quadrant
        at = lambda r, deg: (CX + r * math.cos(math.radians(deg)), CY + r * math.sin(math.radians(deg)))   # noqa: E731
        made = []
        for r in (RI, RO):
            pts = [self.pt(*at(r, a0 + k)) for k in (0, 45, 90)]
            a = self.s.sketchCurves.sketchArcs.addByThreePoints(*pts)
            first = a.startSketchPoint if a.startSketchPoint.geometry.distanceTo(pts[0]) < a.endSketchPoint.geometry.distanceTo(pts[0]) else a.endSketchPoint
            last = a.endSketchPoint if first == a.startSketchPoint else a.startSketchPoint
            made.append((a, first, last))
        (ai, fi, li), (ao, fo, lo) = made
        gc = self.s.geometricConstraints
        gc.addCoincident(ao.centerSketchPoint, ai.centerSketchPoint)
        lines = self.s.sketchCurves.sketchLines
        for (p, q), deg in (((fi, fo), a0), ((li, lo), a0 + 90)):
            line = lines.addByTwoPoints(p, q)
            along_u = deg % 180 == 0
            self.hv(line, 1 if along_u else 0, 0 if along_u else 1)
            gc.addCoincident(ai.centerSketchPoint, line)
        for k, (a, r) in enumerate(((ai, r_in), (ao, r_out))):
            g = a.centerSketchPoint.geometry
            d = self.s.sketchDimensions.addRadialDimension(a, P3(g.x + 0.2 * (k + 1), g.y + 0.2, 0))
            self.param(d, fx(r), f"{name}_r{k}")
        self.dim(0, ai.centerSketchPoint, cx, f"{name}_cx")
        self.dim(1, ai.centerSketchPoint, cy, f"{name}_cy")

    def quarter(self, name, cx, cy, ru, rv, su, sv):
        """A quarter ellipse about (cx, cy): radius ru along model u toward su (+1 or -1), rv along v toward sv; a
        circle when ru and rv are the same expression. The ellipse's axes are held along u and v, its centre and
        radii by the expressions; the quarter's two straight sides run from the centre along u and v to the curve.
        Returns the quarter's profile (the sketch's profile nearest its area)."""
        CX, CY, RU, RV = (self.val(e) for e in (cx, cy, ru, rv))
        c0 = self.pt(CX, CY)
        sk, gc = self.s, self.s.geometricConstraints
        if fx(ru) == fx(rv):
            curve = sk.sketchCurves.sketchCircles.addByCenterRadius(c0, RU * CM)
            g = curve.centerSketchPoint.geometry
            self.param(sk.sketchDimensions.addRadialDimension(curve, P3(g.x + 0.2, g.y + 0.2, 0)), fx(ru), f"{name}_r")
        else:
            major_u = RU > RV
            pu, pv = self.pt(CX + su * RU, CY), self.pt(CX, CY + sv * RV)
            curve = sk.sketchCurves.sketchEllipses.add(c0, pu if major_u else pv, pv if major_u else pu)
            self.hv(curve.majorAxisLine, 1 if major_u else 0, 0 if major_u else 1)
            g = curve.centerSketchPoint.geometry
            big, small = (ru, rv) if major_u else (rv, ru)
            self.param(sk.sketchDimensions.addEllipseMajorRadiusDimension(curve, P3(g.x + 0.3, g.y + 0.3, 0)), fx(big), f"{name}_ra")
            self.param(sk.sketchDimensions.addEllipseMinorRadiusDimension(curve, P3(g.x + 0.4, g.y + 0.2, 0)), fx(small), f"{name}_rb")
        centre = curve.centerSketchPoint
        lines = sk.sketchCurves.sketchLines
        for du, dv in ((1, 0), (0, 1)):                     # the two straight sides, from the centre to the curve
            end = self.pt(CX + su * RU * du, CY + sv * RV * dv)
            line = lines.addByTwoPoints(centre, end)
            self.hv(line, du, dv)
            gc.addCoincident(line.endSketchPoint, curve)
        self.dim(0, centre, cx, f"{name}_cx")
        self.dim(1, centre, cy, f"{name}_cy")
        sk.isComputeDeferred = False
        want = math.pi * RU * RV / 4 * CM * CM
        return min(sk.profiles, key=lambda pr: abs(pr.areaProperties().area - want))

    def point(self, name, u, v):
        """A sketch point held at the model point (u, v)."""
        q = self.s.sketchPoints.add(self.pt(self.val(u), self.val(v)))
        self.dim(0, q, u, f"{name}_x")
        self.dim(1, q, v, f"{name}_y")
        return q

    def corner_fill(self, name, x0, y0, r, su, sv):
        """What fills a square inside corner at (x0, y0) to radius r: the corner's two sides run from it toward
        su (+1 or -1 along model u) and sv (along v), and the arc between them is tangent to both."""
        X0, Y0, R_ = (self.val(e) for e in (x0, y0, r))
        cu, cv = X0 + su * R_, Y0 + sv * R_
        c0, p1, p2 = self.pt(X0, Y0), self.pt(X0, Y0 + sv * R_), self.pt(X0 + su * R_, Y0)
        lines = self.s.sketchCurves.sketchLines
        l1 = lines.addByTwoPoints(c0, p1)                   # along v
        l2 = lines.addByTwoPoints(l1.startSketchPoint, p2)  # along u
        mid = self.pt(cu - su * R_ / math.sqrt(2), cv - sv * R_ / math.sqrt(2))
        a = self.s.sketchCurves.sketchArcs.addByThreePoints(l1.endSketchPoint, mid, l2.endSketchPoint)
        self.hv(l1, 0, 1)
        self.hv(l2, 1, 0)
        gc = self.s.geometricConstraints
        gc.addTangent(a, l1)
        gc.addTangent(a, l2)
        g = a.centerSketchPoint.geometry
        d = self.s.sketchDimensions.addRadialDimension(a, P3(g.x + 0.2, g.y + 0.2, 0))
        self.param(d, fx(r), f"{name}_r")
        self.dim(0, l1.startSketchPoint, x0, f"{name}_x")
        self.dim(1, l1.startSketchPoint, y0, f"{name}_y")


def direction(sketch, along):
    """Fusion's extent direction for the model vector `along`: its positive side is the sketch's normal."""
    o = sketch.s.sketchToModelSpace(P3(0, 0, 0))
    z = sketch.s.sketchToModelSpace(P3(0, 0, 1))
    n = (z.x - o.x, z.y - o.y, z.z - o.z)
    return POS if sum(a * b for a, b in zip(n, along)) > 0 else NEG


def feature(body, kind, name, sketch, length=None, Type=None, Reversed=False, ring=False):
    """FreeCAD's Pad (along the sketch's normal) or Pocket (against it); Reversed flips; Type THROUGH: through all.
    `body` is a holder {"comp", "body"}: the first Pad makes the body. ring: only the profiles with a hole in them
    (a ring between two closed outlines), not the regions inside the inner outline."""
    sketch.s.isComputeDeferred = False
    assert sketch.s.isFullyConstrained, f"{sketch.name} is not fully constrained"
    nrm = Sk.NORMAL[sketch.plane]
    sign = (1 if kind == "Pad" else -1) * (-1 if Reversed else 1)
    along = tuple(sign * c for c in nrm)
    profs = adsk.core.ObjectCollection.create()
    for pr in sketch.s.profiles:
        if not ring or pr.profileLoops.count > 1:
            profs.add(pr)
    assert profs.count, f"{name}: no profile to use"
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
YN = "(params.outside_y - params.wall)"           # the cavity's north face, the north panel's inside face
YJ = f"({YN} - params.panel_inset)"               # the tub ends here in one flat face; the north panel starts
FZ = "(params.wall - params.floor_t)"             # the flat bottom
XR, NR = f"({X} + {R})", f"(-{R})"
YF = "(params.wall - params.front_wall_t)"        # the front wall's outer face, flush with the output connectors
YNO = f"({YN} + params.north_wall_t)"             # the north panel's outer face, flush with the T1S connectors
XS, NS, YS = f"({X} + {R} / 2)", f"(-{R} / 2)", f"({Y} + {R} / 2)"      # screw centre lines
HX0, HX1 = "(params.hood_x0 + params.riser_t)", "(params.hood_x1 - params.riser_t)"       # inside the hood's side walls
GL, GW = "params.groove_land", "params.groove_w"
GI, GO = f"({W} - {GL})", f"({W} - {GL} - {GW})"                            # the groove's inner and outer edges
GRI, GRO = f"(params.cavity_r + {GL})", f"(params.cavity_r + {GL} + {GW})"  # and their radii at the corners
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


def strip(a, d, run):
    """The lid's block over a slope, in section: from the seat up to its top surface, which runs down the slope from
    the raised level (front_z) at a to the low lid's (low_z) at a d run. Its edges are rounded in lid_rounds()."""
    return [(a, SEAT), (f"({a} {d} {run})", SEAT), (f"({a} {d} {run})", "params.low_z"), (a, "params.front_z")]


# Lost from this file on 2026-12-12 (commit 07e7439) and back since 2026-12-16: until then the build only worked
# because Fusion's Python session still held them from earlier runs. bridge.py now runs every script in a namespace
# of its own, so a missing name fails at once.
RS, RH, HP = "params.slope_side_run", "params.slope_hood_run", "params.hip_run"
A = "params.front_y1"                             # the side walls' high seat ends at the band's outer face


def knee(a, sg, run, t):
    """The wall top's section across a slope, with its two knees rounded (params.knee_r): the slope runs from
    (a, HI) down to (a sg run, SEAT), sg "+" or "-" the way it descends along the sketch's u; the profile reaches
    knee_m past each sharp corner and 1 mm below SEAT. Returns (points, fillets) for Sk.filleted."""
    m, ng = "params.knee_m", "-" if sg == "+" else "+"
    low = f"({a} {sg} {run})"
    pts = [(f"({a} {ng} {m})", f"({SEAT} - 1 mm)"), (f"({a} {ng} {m})", HI), (a, HI), (low, SEAT),
           (f"({low} {sg} {m})", SEAT), (f"({low} {sg} {m})", f"({SEAT} - 1 mm)")]
    return pts, {2: ("params.knee_r", 0, f"({a} {ng} {t})"), 3: ("params.knee_r", 0, f"({low} {sg} {t})")}


def groove_band(u0, u1, slopes):
    """The groove along a straight run, in the run's own vertical plane: its bottom is the wall top (as knee())
    lowered by groove_d across the surface, from u0 to u1; its top 1 mm above the highest seat, so the cut also
    takes the air over the groove. slopes: (a, sg, run, t, k) for each slope along the run, in order, as knee();
    k is groove_d * tan(half the slope angle). The bottom's rounds share the wall top's centres."""
    gd, r = "params.groove_d", "params.knee_r"
    top, hi, lo = f"({HI} + 1 mm)", f"({HI} - {gd})", f"({SEAT} - {gd})"
    first_high = slopes[0][1] == "+"
    pts, fillets = [(u0, top), (u0, hi if first_high else lo)], {}
    for i, (a, sg, run, t, k) in enumerate(slopes):
        ng = "-" if sg == "+" else "+"
        low = f"({a} {sg} {run})"
        high_corner = (f"({a} {ng} {k})" if sg == "+" else f"({a} + {k})", hi)
        low_corner = (f"({low} - {k})" if sg == "+" else f"({low} + {k})", lo)
        high = (len(pts), (f"({r} - {gd})", 0, f"({a} {ng} {t})"))
        if sg == "-" and i + 1 < len(slopes):               # a level run between two rounds: hold its height too
            high = (high[0], high[1] + (f"({HI} - {r})",))
        lowf = (len(pts) + 1, (f"({r} + {gd})", 0, f"({low} {sg} {t})"))
        if sg == "+":                                       # walking along u: high corner, then down to the low one
            pts += [high_corner, low_corner]
            fillets.update([high, lowf])
        else:                                               # walking along u: low corner, then up to the high one
            pts += [low_corner, high_corner]
            fillets.update([(len(pts) - 2, lowf[1]), (len(pts) - 1, high[1])])
    last_high = slopes[-1][1] == "-"
    pts += [(u1, hi if last_high else lo), (u1, top)]
    return pts, fillets


def lid_screws(level):
    """(name, x, y) of the lid screws whose seat is at `level`: "hi" under the band, "low", "panel_low", "panel_hi"."""
    mids = [(f"front_{k}", f"((params.{a}_x + params.{b}_x) / 2)", NS) for k, (a, b) in enumerate(zip(OUTPUTS, OUTPUTS[1:]), 1)]
    sides = [(f"{n}_{k}", x, f"params.lid_screw_y{k}") for n, x in (("west", NS), ("east", XS)) for k in (1, 2, 3)]
    north = [("corner_w", NS, YS), ("corner_e", XS, YS)] + [
        (f"north_{t}{k}", x, YS) for k in (1, 2)
        for t, x in (("w", f"params.lid_screw_north_x{k}"), ("e", f"({X} - params.lid_screw_north_x{k})"))]
    hood = "((params.hood_x0 + params.hood_x1) / 2)"
    return {"hi": [("front_w", NS, NS), ("front_e", XS, NS)] + mids + [t for t in sides if t[0].endswith("_1")],
            "low": [t for t in sides if not t[0].endswith("_1")],
            "panel_low": north,
            "panel_hi": [("hood_w", f"({hood} - params.lid_screw_hood_dx)", YS), ("hood_m", hood, YS),
                         ("hood_e", f"({hood} + params.lid_screw_hood_dx)", YS)]}[level]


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


# M4 x 0.7, class 6H, right hand: Fusion's thread table (ISO Metric profile). Fusion draws the hole at the class's
# mean minor diameter, 3.332 mm, whatever diameter the input gives; the drill (tap_d) is 3.3.
TAP_THREAD = ("ISO Metric profile", "M4x0.7", "6H")
M3_THREAD = ("ISO Metric profile", "M3x0.5", "6H")      # the board's screws into the standoffs (2026-12-13)


def tapped(body, p, name, at, where, depth, plane="XY", Reversed=False, thread=None, length="params.thread_len",
           drill="params.tap_d"):
    """Blind M4 tapped holes (user, 2026-12-13): one Fusion hole feature, tapped with a cosmetic thread thread_len
    long from the face, drilled `depth` to the shoulder with the drill's 118 degree point below. The holes sit at
    sketch points held by the parameters and go the way holes() would pocket them."""
    s = Sk(body["comp"], f"{name}Sketch", at, p, plane)
    pts = adsk.core.ObjectCollection.create()
    for n, a, b in where:
        pts.add(s.point(n, a, b))
    s.s.isComputeDeferred = False
    assert s.s.isFullyConstrained, f"{s.name} is not fully constrained"
    nrm = Sk.NORMAL[plane]
    along = tuple((1 if Reversed else -1) * c for c in nrm)          # as feature("Pocket", Reversed=...) cuts
    hf = body["comp"].features.holeFeatures
    thread = thread or TAP_THREAD
    inp = hf.createSimpleInput(VI(fx(drill)))
    assert inp.setPositionBySketchPoints(pts), f"{name}: hole positions refused"
    assert inp.setDistanceExtent(VI(fx(depth))), f"{name}: depth refused"
    assert inp.setToTappedHole(adsk.fusion.ThreadInfo.create(False, True, *thread, True)), f"{name}: no {thread}"
    inp.isModeled = False
    inp.setLengthAndOffset(VI(fx(length)), VI("0 mm"))
    inp.isDefaultDirection = direction(s, along) == NEG              # a hole's own way is against the sketch's normal
    inp.participantBodies = [body["body"]]
    f = hf.add(inp)
    f.name = name
    s.s.isVisible = False
    assert f.sideFaces.count and f.healthState == adsk.fusion.FeatureHealthStates.HealthyFeatureHealthState, \
        f"{name}: {f.errorOrWarningMessage}"
    return f


def upright_radius(body, name, radius, zmax, corners):
    """Round the body's upright edges that stand at the given (x, y) corners (mm) and end below zmax."""
    edges = adsk.core.ObjectCollection.create()
    for e in body["body"].edges:
        g = e.geometry                                     # None at a drill point's tip (a cone's apex)
        if g is None or g.curveType != adsk.core.Curve3DTypes.Line3DCurveType:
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
    s.rect("block", NR, XR, YF, YJ)
    feature(body, "Pad", "Block", s, f"{HI} - {FZ}")
    s = Sk(c, "LowTopSketch", HI, p)                        # north of the band the walls stop under the low lid
    s.rect("low", f"{NR} - 1 mm", f"{XR} + 1 mm", f"({A} - params.knee_m)", f"{YN} + 1 mm")
    feature(body, "Pocket", "LowTop", s, f"{HI} - {SEAT}")
    for name, x0, length in (("SlopeWest", NR, f"{R} + {W}"), ("SlopeEast", f"({X} - {W})", f"{W} + {R}")):
        s = Sk(c, f"{name}Sketch", x0, p, "YZ")           # the side wall slopes down north of the band, knees rounded
        s.filleted("slope", *knee(A, "+", RS, "params.knee_t_side"))
        feature(body, "Pad", name, s, length)
    s = Sk(c, "CavitySketch", HI, p)                        # version 15's inside, open to the north
    s.rect("cavity", W, f"({X} - {W})", W, f"{YN} + 1 mm")
    feature(body, "Pocket", "Cavity", s, f"{HI} - {W}")
    connector(body, p, OUTPUTS, "at13", YF, W, False)
    tapped(body, p, "LidThreadsHigh", HI, lid_screws("hi"), "params.thread")
    tapped(body, p, "LidThreadsLow", SEAT, lid_screws("low"), "params.thread")
    tapped(body, p, "PanelThreads", YJ, panel_screws(), "params.thread", "XZ", Reversed=True)
    # The cavity's two front corners (its other two are at the north panel); the board's corners are rounded for it.
    upright_radius(body, "CavityRadius", "params.cavity_r", 1e9,
                   [(p["wall"], p["wall"]), (p["outside_x"] - p["wall"], p["wall"])])
    under_board(body, p)
    # The gasket groove: the front run and its two corners level under the band, and each side wall's run in its own
    # plane over the slope, up to the joint; the north panel cuts the rest (its two corners are wholly in the panel).
    s = Sk(c, "GrooveRingSketch", HI, p)
    s.rrect("outer", GO, f"({X} - {GO})", GO, f"({YN} + {GL} + {GW})", GRO, GRO)
    s.rrect("inner", GI, f"({X} - {GI})", GI, f"({YN} + {GL})", GRI, GRI)
    feature(body, "Pocket", "GrooveRing", s, "params.groove_d", ring=True)
    for name, x0, rev in (("West", GI, False), ("East", f"({X} - {GI})", True)):
        s = Sk(c, f"GrooveSide{name}Sketch", x0, p, "YZ")
        s.filleted("groove", *groove_band(f"({W} + params.cavity_r)", f"({YN} - params.cavity_r)",
                                          [(A, "+", RS, "params.knee_t_side", "params.groove_k_side")]))
        feature(body, "Pocket", f"GrooveSide{name}", s, "params.groove_w", Reversed=rev)
    return body


def groove_corners(body, p):
    """The groove's two north corners, level under the low lid: quarter rings about the cavity's north corners,
    which the north panel rounds (CornerFill). Wholly in the panel since the joint moved south (2026-12-14)."""
    s = Sk(body["comp"], "GrooveCornersSketch", SEAT, p)
    cy = f"({YN} - params.cavity_r)"
    s.sector("west", f"({W} + params.cavity_r)", cy, GRI, GRO, 1)
    s.sector("east", f"({X} - {W} - params.cavity_r)", cy, GRI, GRO, 0)
    feature(body, "Pocket", "GrooveCorners", s, "params.groove_d")


# ---------------------------------------------------------------- under the board (2026-12-13, "try it all")
BZ = "params.board_z0"                                    # the board's underside
SWITCHES = ("u601", "u701", "u801")
MOUNTS = ("mh901", "mh902", "mh903", "mh904")          # the board's four M3 holes (2026-12-14)


def under_board(body, p):
    """What the tub holds up under the board: a ledge round its south, west and east edges (the north edge's is on
    the panel), a standoff with an M3 thread at each mounting hole, a pillar under each output switch's package
    (A) and a pad either side of it under the board's copper (B). Everything clears the board's bottom-side parts
    as it slides 15.1 mm south onto its place (see params.py's UNDER). The tub's ledge ends at the joint (YJ)."""
    c = body["comp"]
    lw, r = "params.ledge_w", "(params.board_r - params.ledge_w)"
    s = Sk(c, "LedgeSketch", W, p)                                    # the cavity's floor, up to the board, as far
    s.rect("ledge", W, f"({X} - {W})", W, YJ)                         # as the tub goes
    feature(body, "Pad", "Ledge", s, f"{BZ} - {W}")
    s = Sk(c, "LedgeInsideSketch", BZ, p)                             # all but ledge_w under the board's edges,
    s.rrect("inside", f"(params.board_x0 + {lw})", f"(params.board_x1 - {lw})",   # its corners round the board's
            f"(params.board_y0 + {lw})", f"({YN} + 4 mm)", r, r)                   # open to the north
    feature(body, "Pocket", "LedgeInside", s, f"{BZ} - {W}")
    side_blocks(body, p)
    tapped(body, p, "StandoffThreads", BZ, [(ref, f"params.{ref}_x", f"params.{ref}_y") for ref in MOUNTS],
           "params.m3_depth", thread=M3_THREAD, length="params.m3_thread", drill="2.5 mm")
    s = Sk(c, "PillarSketch", W, p)                                   # A: under each switch's package
    for u in SWITCHES:
        x, y = f"params.{u}_x", f"params.{u}_y"
        s.rect(u, f"({x} - params.pillar_w / 2)", f"({x} + params.pillar_w / 2)",
               f"({y} - params.pillar_l / 2)", f"({y} + params.pillar_l / 2)")
    feature(body, "Pad", "Pillars", s, f"params.pillar_top - {W}")
    s = Sk(c, "HeatPadSketch", W, p)                                  # B: beside each switch, from the front ledge
    y0 = f"(params.board_y0 + {lw})"
    for u in SWITCHES:
        x = f"params.{u}_x"
        s.rect(f"{u}_w", f"({x} + params.hpw_x0)", f"({x} + params.hpw_x1)", y0, "params.hpw_y1")
        s.rect(f"{u}_e", f"({x} + params.hpe_x0)", f"({x} + params.hpe_x1)", y0, "params.hpe_y1")
    feature(body, "Pad", "HeatPads", s, f"{BZ} - params.heat_pad_t - {W}")


def side_blocks(body, p):
    """The two blocks along the side walls (user, 2026-12-14), to the joint, MH901 to MH904 inside them. Since
    2026-12-15 (user: "simplify this shape a little bit and smooth out the corners") each ends to the south in one
    S-curve with no corner (Sk.scurve: from the block's inner face at block_top into the ledge's inside face at
    block_foot), and the pin tails of J904 pin 1 and J909 pin 2 pass south of it, so the blocks have no slot.
    The panel holds the blocks' last panel_inset (panel_ledge())."""
    c = body["comp"]
    bw, lw = "params.block_w", "params.ledge_w"
    yt, yb, r2 = "params.block_top", "params.block_foot", "params.block_fillet"
    s = Sk(c, "SideBlocksSketch", W, p)
    s.scurve("west", W, f"({W} + {bw})", YJ, yt, f"(params.board_x0 + {lw})", yb, r2)
    s.scurve("east", f"({X} - {W})", f"({X} - {W} - {bw})", YJ, yt, f"(params.board_x1 - {lw})", yb, r2)
    feature(body, "Pad", "SideBlocks", s, f"{BZ} - {W}")


def panel_ledge(body, p):
    """The ledge under the board's north edge and the ends of its side rails, on the north panel's own floor (the
    panel goes on after the board): ledge_w under the board's edges, round its north corners."""
    lw, r = "params.ledge_w", "(params.board_r - params.ledge_w)"
    s = Sk(body["comp"], "LedgeNorthSketch", W, p)
    s.rect("ledge", W, f"({X} - {W})", YJ, YN)                                    # joins the corner fills
    feature(body, "Pad", "LedgeNorth", s, f"{BZ} - {W}")
    s = Sk(body["comp"], "LedgeNorthInsideSketch", BZ, p)
    s.rrect("inside", f"(params.board_x0 + {lw})", f"(params.board_x1 - {lw})",
            f"(params.board_y0 + {lw})", f"(params.board_y1 - {lw})", r, r)
    feature(body, "Pocket", "LedgeNorthInside", s, f"{BZ} - {W}")
    bw = "params.block_w"                                                         # the side blocks' last panel_inset
    s = Sk(body["comp"], "SideBlocksNorthSketch", W, p)
    s.rect("west", W, f"({W} + {bw})", YJ, YN)
    s.rect("east", f"({X} - {W} - {bw})", f"({X} - {W})", YJ, YN)
    feature(body, "Pad", "SideBlocksNorth", s, f"{BZ} - {W}")
    yl = p["board_y1"] - p["ledge_w"]                                             # where each meets the north ledge
    upright_radius(body, "SideBlockNorthRadius", "params.block_r", p["board_z0"] + 0.01,
                   [(p["wall"] + p["block_w"], yl), (p["outside_x"] - p["wall"] - p["block_w"], yl)])


# ---------------------------------------------------------------- the north panel
def create_panel(root, p):
    body = new_body(root, "NorthPanel")
    c = body["comp"]
    s = Sk(c, "PlateSketch", FZ, p)                         # from the joint: the plate and a strip of floor and walls
    s.rect("plate", NR, XR, YJ, YNO)
    feature(body, "Pad", "Plate", s, f"{SEAT} - {FZ}")
    s = Sk(c, "PanelCavitySketch", SEAT, p)                 # the cavity's north end, open to the south and the top
    s.rect("cavity", W, f"({X} - {W})", f"({YJ} - 1 mm)", YN)
    feature(body, "Pocket", "PanelCavity", s, f"{SEAT} - {W}")
    s = Sk(c, "TallSketch", SEAT, p)                        # under the hood it stands to the hood's cap
    s.rect("tall", "(params.hood_x0 + params.knee_m)", "(params.hood_x1 - params.knee_m)", YN, YNO)
    feature(body, "Pad", "Tall", s, f"{HIH} - {SEAT}")
    s = Sk(c, "SlopeSketch", YN, p, "XZ")                   # the tall section slopes down either side of the hood
    s.filleted("west", *knee("params.hood_x0", "-", RH, "params.knee_t_hood"))
    s.filleted("east", *knee("params.hood_x1", "+", RH, "params.knee_t_hood"))
    feature(body, "Pad", "Slopes", s, "params.north_wall_t", Reversed=True)
    s = Sk(c, "CornerFillSketch", W, p)                     # rounds the cavity's north corners, as the tub's front ones
    corner_fills(s)
    feature(body, "Pad", "CornerFill", s, f"{SEAT} - {W}")
    connector(body, p, T1S, "atm13", YNO, YN, True)
    holes(body, p, "ScrewHoles", YJ, panel_screws(), "params.clear_d", None, "XZ", Type=THROUGH)
    tapped(body, p, "LidThreadsLow", SEAT, lid_screws("panel_low"), "params.thread")
    tapped(body, p, "LidThreadsHigh", HIH, lid_screws("panel_hi"), "params.thread")
    s = Sk(c, "GrooveNorthSketch", f"({YN} + {GL})", p, "XZ")     # the groove along the panel, over both slopes
    s.filleted("groove", *groove_band(f"({W} + params.cavity_r)", f"({X} - {W} - params.cavity_r)",
                                      [("params.hood_x0", "-", RH, "params.knee_t_hood", "params.groove_k_hood"),
                                       ("params.hood_x1", "+", RH, "params.knee_t_hood", "params.groove_k_hood")]))
    feature(body, "Pocket", "GrooveNorth", s, "params.groove_w")
    groove_corners(body, p)
    s = Sk(c, "GrooveSidesNorthSketch", SEAT, p)            # each side run from the joint to its corner, level
    s.rect("west", GO, GI, f"({YJ} - 1 mm)", f"({YN} - params.cavity_r)")
    s.rect("east", f"({X} - {GI})", f"({X} - {GO})", f"({YJ} - 1 mm)", f"({YN} - params.cavity_r)")
    feature(body, "Pocket", "GrooveSidesNorth", s, "params.groove_d")
    panel_ledge(body, p)
    return body


def corner_fills(s):
    s.corner_fill("west", W, YN, "params.cavity_r", 1, -1)
    s.corner_fill("east", f"({X} - {W})", YN, "params.cavity_r", -1, -1)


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

    # A screw pad under the low plate at each receptacle (user, 2026-12-13: "one solid shape for all 4 screw bosses
    # instead of 4 individual columns"): a square over the screw square with rounded corners, reaching as far as the
    # four Ø boss_d columns it replaces did, boss_h deep; the receptacle's hole goes through its middle.
    s = Sk(c, "ReceptaclePadSketch", SEAT, p)
    for ref in RECEPTACLES:
        h = "(params.rec_square / 2 + params.boss_d / 2)"
        s.rrect(ref, f"(params.{ref}_x - {h})", f"(params.{ref}_x + {h})", f"(params.{ref}_y - {h})",
                f"(params.{ref}_y + {h})", "(params.boss_d / 2)", "(params.boss_d / 2)")
    feature(body, "Pad", "ReceptaclePads", s, "params.boss_h", Reversed=True)

    # Locating lip: inside the two side walls north of the band, and inside the north panel either
    # side of the hood. Under the band and the hood the connectors leave no room for one.
    # lip_gap from the walls (2026-12-15; line to line before), its inside corners rounded to inside_r (user: "filet
    # the inside corners"), a lead-in on its bottom outside edge.
    lt, g = "params.lip_t", "params.lip_gap"
    WG, XG, YG = f"({W} + {g})", f"({X} - {W} - {g})", f"({YN} - {g})"     # the lip's outside faces
    s = Sk(c, "LipSidesSketch", SEAT, p)
    s.rect("west", WG, f"({WG} + {lt})", f"({BY} + 2 * {W})", f"({YG} - {lt})")
    s.rect("east", f"({XG} - {lt})", XG, f"({BY} + 2 * {W})", f"({YG} - {lt})")
    feature(body, "Pad", "LipSides", s, "params.lip_h", Reversed=True)
    s = Sk(c, "LipNorthSketch", SEAT, p)
    s.rect("west", WG, "(params.hood_x0 - 1 mm)", f"({YG} - {lt})", YG)
    s.rect("east", "(params.hood_x1 + 1 mm)", XG, f"({YG} - {lt})", YG)
    feature(body, "Pad", "LipNorth", s, "params.lip_h", Reversed=True)
    ro = f"(params.cavity_r - {g})"
    s = Sk(c, "LipCornersSketch", SEAT, p)                 # the lip follows the cavity's rounded north corners
    s.corner_fill("west", WG, YG, ro, 1, -1)
    s.corner_fill("east", XG, YG, ro, -1, -1)
    feature(body, "Pocket", "LipCorners", s, "params.lip_h")
    v = lambda k: p[k]                                       # noqa: E731
    wg, xg, yg = v("wall") + v("lip_gap"), v("outside_x") - v("wall") - v("lip_gap"), v("outside_y") - v("wall") - v("lip_gap")
    seat = v("low_z") - v("lid_t")
    upright_radius(body, "LipInsideRadius", "params.inside_r", seat + 0.01,
                   [(wg + v("lip_t"), yg - v("lip_t")), (xg - v("lip_t"), yg - v("lip_t"))])
    zb = seat - v("lip_h")
    edges = adsk.core.ObjectCollection.create()
    for pt in ((wg, (yg + v("front_y1")) / 2, zb), (xg, (yg + v("front_y1")) / 2, zb)):   # each side's outside
        edges.add(edge_through(body, pt))                                                # bottom edge, chained
    ch = c.features.chamferFeatures                                                      # round its corner
    inp = ch.createInput2()
    inp.chamferEdgeSets.addEqualDistanceChamferEdgeSet(edges, VI(fx("params.lip_chamfer")), True)
    f = ch.add(inp)
    f.name = "LipLeadIn"

    s = Sk(c, "ReceptacleHoleSketch", "params.low_z", p)
    for ref in RECEPTACLES:
        s.circle(ref, f"params.{ref}_x", f"params.{ref}_y", "params.rec_d")
    feature(body, "Pocket", "ReceptacleHoles", s, Type=THROUGH)
    # The receptacles' four M4 screws go into blind tapped holes in the pads (user, 2026-12-13: no path for water
    # into the cavity; "Tapped in the aluminium"): drilled tap_d from the lid's top, rec_hole deep, so thread_len of
    # full thread and metal left under the drill's point.
    where = [(f"{ref}_{ty}{tx}", f"(params.{ref}_x {sx} params.rec_square / 2)", f"(params.{ref}_y {sy} params.rec_square / 2)")
             for ref in RECEPTACLES for sx, tx in (("-", "w"), ("+", "e")) for sy, ty in (("-", "s"), ("+", "n"))]
    tapped(body, p, "ReceptacleThreads", "params.low_z", where, "params.rec_hole")

    # Sloped shoulders (see FreeCAD's model.py for the reasoning).
    TOP, LOW = "params.front_z", "params.low_z"
    hx0, hx1 = "params.hood_x0", "params.hood_x1"
    yn = f"({YN} - {W})"                                     # the hood blocks reach full height from here
    # Each block ends in a quarter cone (block_cones()), so the two side blocks and the hood's run only as far
    # as the slope's end: x 2 W from the side walls' outer faces, y yn along the hood (user, 2026-12-12: option 2).
    sides = (("West", NR, NR), ("East", f"({X} - 2 * {W})", f"({X} - {W})"))
    for name, x_block, x_wall in sides:
        s = Sk(c, f"SlopeBlock{name}Sketch", x_block, p, "YZ")
        s.poly("block", strip(A, "+", RS))
        feature(body, "Pad", f"SlopeBlock{name}", s, f"{R} + 2 * {W}")
    s = Sk(c, "SlopeBlockHoodSketch", yn, p, "XZ")
    s.poly("west", strip(hx0, "-", RH))
    s.poly("east", strip(hx1, "+", RH))
    feature(body, "Pad", "SlopeBlockHood", s, f"{W} + params.north_wall_t", Reversed=True)
    block_cones(body, p)
    every = [t for level in ("hi", "low", "panel_low", "panel_hi") for t in lid_screws(level)]
    holes(body, p, "ScrewHoles", "params.front_z", every, "params.clear_d", None, Type=THROUGH)
    # The seat over each slope and its rounded knees: where a knee's round runs in under the band's or the hood's
    # hollow, the lid is first filled down to the seat there (KneeFill), then everything below the wall top goes.
    s = Sk(c, "KneeFillSketch", SEAT, p)
    s.rect("west", NR, W, f"({A} - params.knee_m)", BY)
    s.rect("east", f"({X} - {W})", XR, f"({A} - params.knee_m)", BY)
    s.rect("hood_west", HX0, f"({hx0} + params.knee_m)", YN, YNO)
    s.rect("hood_east", f"({hx1} - params.knee_m)", HX1, YN, YNO)
    feature(body, "Pad", "KneeFill", s, f"{HI} - {SEAT}")
    for name, x_block, x_wall in sides:                      # the side walls' slopes, and their high seat under the riser
        s = Sk(c, f"SlopeSeat{name}Sketch", x_wall, p, "YZ")
        s.filleted("seat", *knee(A, "+", RS, "params.knee_t_side"))
        feature(body, "Pocket", f"SlopeSeat{name}", s, f"{W} + {R}", Reversed=True)
    s = Sk(c, "SlopeSeatHoodSketch", YN, p, "XZ")            # the north panel's slopes, and its tall section's ends
    s.filleted("west", *knee(hx0, "-", RH, "params.knee_t_hood"))
    s.filleted("east", *knee(hx1, "+", RH, "params.knee_t_hood"))
    feature(body, "Pocket", "SlopeSeatHood", s, "params.north_wall_t")

    # Inside corner radius: the hood's two inside corners (its other two are at the north panel).
    upright_radius(body, "HoodInsideRadius", "params.inside_r", p["hood_z"] - p["lid_t"] + 0.01,
                   [(p["hood_x0"] + p["riser_t"], p["hood_y0"] + p["riser_t"]), (p["hood_x1"] - p["riser_t"], p["hood_y0"] + p["riser_t"])])
    lid_rounds(body, p)
    return body


def block_cones(body, p):
    """Each sloped block of the lid ends in a quarter cone (user, 2026-12-12: "a simpler smooth blended corner",
    drawn; chosen as the plan of record over the hipped ends, "Option 2 is plan of record"): apex at the slope's
    top corner, base on the low lid's top a quarter ellipse about the point under it, reaching the slope's run
    along the slope (so the cone meets the slope's end tangent, with no edge) and hip_run (as far as the 60 degree
    hip of before) away from it; beside the hood, where slope and hip are both 60 degrees, a quarter circle. Each
    a loft from the base to the apex, joined to the lid; every point and radius held by the parameters."""
    W, A, X = "params.wall", "params.front_y1", "params.outside_x"
    yn = f"({YN} - {W})"
    HP, RS, RH = "params.hip_run", "params.slope_side_run", "params.slope_hood_run"
    comp = body["comp"]
    cones = [("SideWest", f"(2 * {W})", A, HP, RS, 1, 1), ("SideEast", f"({X} - 2 * {W})", A, HP, RS, -1, 1),
             ("HoodWest", "params.hood_x0", yn, RH, RH, -1, -1), ("HoodEast", "params.hood_x1", yn, RH, RH, 1, -1)]
    for name, cx, cy, ru, rv, su, sv in cones:
        base = Sk(comp, f"Cone{name}BaseSketch", "params.low_z", p)
        prof = base.quarter("base", cx, cy, ru, rv, su, sv)
        tip = Sk(comp, f"Cone{name}ApexSketch", "params.front_z", p)
        apex = tip.point("apex", cx, cy)
        tip.s.isComputeDeferred = False
        lofts = comp.features.loftFeatures
        li = lofts.createInput(FEAT.JoinFeatureOperation)
        li.loftSections.add(prof)
        li.loftSections.add(apex)
        li.isSolid = True
        f = lofts.add(li)
        f.name = f"Cone{name}"
        base.s.isVisible = tip.s.isVisible = False


def lid_rounds(body, p):
    """The lid's outside, rounded where the raised band and hood meet the slopes and the low lid (user, 2026-12-12:
    "smooth curves just like you just made the wall slopes", then "make these areas look better and smoother"):
    one fillet feature, each slope's upper edge and foot (running on round its cone) at lid_knee_r (as the wall top
    under it), and at top_round_r the band's and the hood's top edges, the hood's two outer corners, the edges where
    each cone meets the band's riser or the hood's side, and the feet of the band and the hood, with tangent chains
    followed, so Fusion blends them where they meet. Edges are found by a point on them (mm), from the values at
    build time. (Option 1, hipped ends with their edges and feet rounded too, is kept as the Fusion design
    node60-lid-option-1, not built by this file.)"""
    v = lambda k: p[k]                                        # noqa: E731
    X, W, R = v("outside_x"), v("wall"), v("rim")
    A, RS, RH, HP = v("front_y1"), v("slope_side_run"), v("slope_hood_run"), v("hip_run")   # HP: the side cones' reach
    TOP, LOW = v("front_z"), v("low_z")
    hx0, hx1, hy0 = v("hood_x0"), v("hood_x1"), v("hood_y0")
    yn = v("outside_y") - 2 * W                               # the hood blocks reach full height from here
    ys = yn - RH                                              # the hood's cones end here
    yno = v("outside_y") - W + v("north_wall_t")
    mid = (TOP + LOW) / 2
    knees = [((-R + 2 * W) / 2, A, TOP), (X + (R - 2 * W) / 2, A, TOP),           # each slope's upper edge
             (hx0, (yn + yno) / 2, TOP), (hx1, (yn + yno) / 2, TOP),
             ((-R + 2 * W) / 2, A + RS, LOW), (X + (R - 2 * W) / 2, A + RS, LOW),   # and its foot, which runs on
             (hx0 - RH, (yn + yno) / 2, LOW), (hx1 + RH, (yn + yno) / 2, LOW)]     # round the cone (tangent chain)
    pts = [(X / 2, A, TOP),                                                     # the band's north top edge
           (hx0, (hy0 + yn) / 2, TOP), (hx1, (hy0 + yn) / 2, TOP), ((hx0 + hx1) / 2, hy0, TOP),   # the hood's top edges
           (hx0, hy0, mid), (hx1, hy0, mid),                                    # and its two outer corners
           (2 * W + HP / 2, A, mid), (X - 2 * W - HP / 2, A, mid),               # where each cone meets the band's
           (hx0, (ys + yn) / 2, mid), (hx1, (ys + yn) / 2, mid),                 # riser or the hood's side (a line)
           (X / 2, A, LOW),                                                     # the band's and the hood's feet
           (hx0, (hy0 + ys) / 2, LOW), (hx1, (hy0 + ys) / 2, LOW), ((hx0 + hx1) / 2, hy0, LOW)]
    round_edges(body, "TopRounds", [("params.lid_knee_r", knees), ("params.top_round_r", pts)], chain=True)


def edge_through(body, pt, tol=0.02):
    """The body's edge that passes within tol (mm) of the point."""
    q = P3(pt[0] * CM, pt[1] * CM, pt[2] * CM)
    best = None
    for e in body["body"].edges:
        if e.evaluator is None:                            # a drill point's tip (a cone's apex) has no curve
            continue
        ok, par = e.evaluator.getParameterAtPoint(q)
        if not ok:
            continue
        ok, at = e.evaluator.getPointAtParameter(par)
        lo, hi = e.evaluator.getParameterExtents()[1:]
        if ok and lo - 1e-9 <= par <= hi + 1e-9:
            d = at.distanceTo(q) / CM
            if d < tol and (best is None or d < best[0]):
                best = (d, e)
    assert best, f"no edge through {tuple(round(c, 3) for c in pt)}"
    return best[1]


def round_edges(body, name, sets, chain=False):
    """One fillet feature: sets = [(radius, [point on each edge])], each its own edge set, so Fusion blends them."""
    fl = body["comp"].features.filletFeatures
    inp = fl.createInput()
    for radius, pts in sets:
        edges = adsk.core.ObjectCollection.create()
        for pt in pts:
            edges.add(edge_through(body, pt))
        inp.edgeSetInputs.addConstantRadiusEdgeSet(edges, VI(fx(radius)), chain)
    f = fl.add(inp)
    f.name = name
    return f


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
    if CFG.get("holes"):
        write_holes(design, CFG["holes"])
    if CFG.get("f3d"):
        version = doc.dataFile.versionNumber
        if version != CFG.get("f3d_version"):
            em.execute(em.createFusionArchiveExportOptions(CFG["f3d"]))
            print("exported", CFG["f3d"])
        print(f"f3d version {version}")


def write_holes(design, path):
    """The design's tapped holes as JSON for the drawings (a STEP file has no cosmetic threads): per hole feature,
    its thread, drilled diameter and depth, thread length, tip angle, and each hole's centre on its face and its
    direction (mm, the enclosure frame)."""
    root, out = design.rootComponent, []
    for name in BODIES:
        comp = root.occurrences.itemByName(f"{name}:1").component
        for k in range(comp.features.holeFeatures.count):
            h = comp.features.holeFeatures.item(k)
            if h.isSuppressed or not h.thread:
                continue
            t, info = h.thread, h.thread.threadInfo
            d = h.direction
            pts = h.holePositionDefinition.sketchPoints
            out.append({"body": name, "feature": h.name, "thread": info.threadDesignation, "class": info.threadClass,
                        "type": info.threadType, "major_d": round(info.majorDiameter * 10, 4),
                        "drill_d": round(h.holeDiameter.value * 10, 4), "depth": round(h.extentDefinition.distance.value * 10, 4),
                        "thread_length": None if t.isFullLength else round(t.threadLength.value * 10, 4),
                        "tip_angle": round(math.degrees(h.tipAngle.value), 3), "modeled": t.isModeled,
                        "direction": [round(c, 6) for c in (d.x, d.y, d.z)],
                        "at": [[round(c / CM, 4) for c in (q.worldGeometry.x, q.worldGeometry.y, q.worldGeometry.z)]
                               for q in (pts.item(i) for i in range(pts.count))]})
    with open(path, "w") as fh:
        json.dump(out, fh, indent=1)
    print(f"holes: {sum(len(h['at']) for h in out)} tapped holes in {len(out)} features -> {path}")


def wait_for_version(doc, before, timeout=120):
    """The version a save made. Fusion uploads in the background and keeps reporting the old version number for
    a while after save() returns (2707.1.23), so wait for it to move on, or a stale number would skip the .f3d."""
    import time
    t = time.time()
    while time.time() - t < timeout:
        adsk.doEvents()
        f = doc.dataFile
        if f and f.versionNumber > before:
            return f.versionNumber
        time.sleep(0.5)
    raise RuntimeError(f"the save did not show up as a new version within {timeout} s (still {before})")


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


def make_all(root, p):
    """The three bodies, then the chamfer on their outside edges (which needs all three to tell outside from joint)."""
    made = {name: make(root, p) for name, make in BODIES.items()}
    outer_chamfers(root, made)


GRID = (0.07, 0.21, 0.36, 0.5, 0.64, 0.79, 0.93)      # where on a face's parameter range outside_face() looks


def outside_face(root, comps, face):
    """Does the face look out of the closed case: from every point of a 7 x 7 grid on it, a ray along its outward
    normal meets none of the three bodies (a face on a joint starts inside the next body; a hole's wall, the cavity
    and the groove see across). A grid, not one point: a wall top under the lid sees the sky through a screw's
    clearance hole. A face no grid point lands on counts as not outside."""
    ev = face.evaluator
    rng = ev.parametricRange()
    seen = 0
    for i in GRID:
        for k in GRID:
            uv = adsk.core.Point2D.create(rng.minPoint.x + (rng.maxPoint.x - rng.minPoint.x) * i,
                                          rng.minPoint.y + (rng.maxPoint.y - rng.minPoint.y) * k)
            if not ev.isParameterOnFace(uv):
                continue
            ok, pt = ev.getPointAtParameter(uv)
            ok, n = ev.getNormalAtParameter(uv)
            start = P3(pt.x + n.x * 0.002, pt.y + n.y * 0.002, pt.z + n.z * 0.002)          # 0.02 mm out
            hits = root.findBRepUsingRay(start, n, adsk.fusion.BRepEntityTypes.BRepFaceEntityType, -1.0, False)
            if any(h.body.parentComponent.name in comps for h in hits):
                return False
            seen += 1
    return seen > 0


def outer_chamfers(root, made):
    """outer_chamfer at 45 degrees on every sharp, convex edge between two outside faces of the closed case (user,
    2026-12-12): the box's edges, the band's and the hood's top edges where no round is, the slopes' outer edges and
    the rounds' ends there. Edges are chosen from the geometry at build time; each body's set is one feature,
    OuterChamfer, its last. Not chamfered: joints between the pieces, holes and cutouts, the cavity, the groove (the
    drawing's notes ask only a deburr there)."""
    comps = {b["comp"].name for b in made.values()}
    for name, body in made.items():
        b = body["comp"].bRepBodies.item(0)
        outside = {}
        edges = adsk.core.ObjectCollection.create()
        for e in b.edges:
            fs = [e.faces.item(k) for k in range(e.faces.count)]
            if len(fs) != 2:
                continue
            if not all(outside.setdefault(f.tempId, outside_face(root, comps, f)) for f in fs):
                continue
            q = e.pointOnEdge
            n1, n2 = (f.evaluator.getNormalAtPoint(q)[1] for f in fs)
            if n1.dotProduct(n2) > 0.9:                                # smooth (a round's edge) or nearly flat
                continue
            m = n1.copy()
            m.add(n2)
            m.normalize()
            probe = P3(q.x + m.x * 0.005, q.y + m.y * 0.005, q.z + m.z * 0.005)
            if b.pointContainment(probe) != adsk.fusion.PointContainment.PointOutsidePointContainment:
                continue                                               # a concave edge
            edges.add(e)
        if not edges.count:
            continue
        ch = body["comp"].features.chamferFeatures
        inp = ch.createInput2()
        inp.chamferEdgeSets.addEqualDistanceChamferEdgeSet(edges, VI("outer_chamfer"), True)
        f = ch.add(inp)
        f.name = "OuterChamfer"
        print(f"{name}: OuterChamfer on {edges.count} edges")


def build_new(app):
    doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    design = adsk.fusion.Design.cast(app.activeProduct)
    design.designType = adsk.fusion.DesignTypes.ParametricDesignType
    design.fusionUnitsManager.distanceDisplayUnits = adsk.fusion.DistanceUnits.MillimeterDistanceUnits
    write_params(design, DATA, create=True)
    make_all(design.rootComponent, DATA["params"])
    return doc, design


def listing(design):
    """Each component's features and sketches, and the timeline's names."""
    root, out = design.rootComponent, {}
    for name in BODIES:
        occ = root.occurrences.itemByName(f"{name}:1")
        c = occ.component if occ else None
        out[name] = {"features": [c.features.item(k).name for k in range(c.features.count)] if c else [],
                     "sketches": [c.sketches.item(k).name for k in range(c.sketches.count)] if c else []}
    tl = design.timeline
    out["timeline"] = [tl.item(i).name for i in range(tl.count)]
    return out


def made_by_hand(design):
    """What in the design the previous model.py does not make (CFG["known"]), nor the board's link."""
    have, known, out = listing(design), CFG["known"], []
    for name in BODIES:
        for part in ("features", "sketches"):
            out += [f"{name}: {part[:-1]} {n}" for n in have[name][part] if n not in known[name][part]]
    board = {f"Component Insert {CFG['board']}:1", "Pin1"}
    out += [f"timeline: {n}" for n in have["timeline"] if n not in known["timeline"] and n not in board]
    return out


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
        if CFG.get("list"):
            print("LISTING" + json.dumps(listing(design)))
    elif mode == "rebuild":                            # the user's word, for a change beyond parameters
        doc = find_document(app)
        if doc.isModified:
            raise RuntimeError(f"{CFG['document']} has unsaved changes in Fusion: save or discard them first")
        design = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType"))
        hand = made_by_hand(design)
        if hand:
            raise RuntimeError("the design holds work the scripts did not make, so it is not rebuilt: " + "; ".join(hand))
        root = design.rootComponent
        for name in BODIES:
            root.occurrences.itemByName(f"{name}:1").deleteMe()
        changed, added, stale = write_params(design, DATA)
        for line in changed + added:
            print("parameter", line)
        for name in stale:
            print("PROBLEM the design has a parameter the scripts no longer give:", name)
        make_all(root, DATA["params"])
        save = lambda: doc.save(CFG["message"][:900])   # noqa: E731
        print("rebuilt Tub, NorthPanel and Lid")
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
        before = doc.dataFile.versionNumber if doc.isSaved and doc.dataFile else 0
        save()
        version = wait_for_version(doc, before)
        print(f"saved {CFG['project']}/{CFG['folder']}/{CFG['document']}, version {version}")
    export(design, doc)
    if CFG.get("close"):
        doc.close(False)
