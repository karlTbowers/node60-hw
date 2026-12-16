# Versions 3 (wedge) and 4 (sealed), the two-piece cases without an O-ring (2026-12-16). Not run on its own: build.py
# appends it after two-piece/model.py, whose helpers it uses. Figures: variants.py's WEDGE and SEALED.
IN = "params.screw_in"
WSX, ESX = f"(-{IN})", f"({X} + {IN})"                        # noqa: F821  the side walls' screw lines


def seal_chamfer(body, name, chains, probes):
    """The joint's inside edge broken seal_w back on the joint face and seal_d down the wall: one chamfer feature, a set
    per entry of `chains` = ([point on each edge], follow tangents). Fusion gives the two distances to an edge's faces in
    an order of its own, so `probes` = [(chain, point inside the cut if right)] are tried and a set turned over if not."""
    flips = [False] * len(chains)
    for _ in range(2):
        ch = body["comp"].features.chamferFeatures
        inp = ch.createInput2()
        for (pts, follow), flip in zip(chains, flips):
            edges = adsk.core.ObjectCollection.create()
            for pt in pts:
                edges.add(edge_through(body, pt))
            inp.chamferEdgeSets.addTwoDistancesChamferEdgeSet(edges, VI("seal_w"), VI("seal_d"), flip, follow)
        f = ch.add(inp)
        f.name = name
        b = body["comp"].bRepBodies.item(0)
        wrong = {k for k, q in probes if b.pointContainment(P3(*(c * CM for c in q))) == adsk.fusion.PointContainment.PointInsidePointContainment}
        if not wrong:
            return f
        f.deleteMe()
        flips = [fl != (k in wrong) for k, fl in enumerate(flips)]
    raise RuntimeError(f"{name}: no way round fits")


def poly(s, name, pts):
    """Sk.poly(), checked. Held along an axis on which it lines up with the corner before it, a corner can jump onto that
    corner, and its other dimension, a distance, then takes it to the wrong side of zero (2026-12-16). So the
    coordinate that differs is held first, and every corner must end where the parameters say."""
    vals = [(s.val(a), s.val(b)) for a, b in pts]
    ls = s.closed(vals)
    for k, (a, b) in enumerate(pts):
        order = (1, 0) if abs(vals[k][0] - vals[k - 1][0]) < 1e-6 else (0, 1)
        for axis in order:
            s.dim(axis, ls[k].startSketchPoint, (a, b)[axis], f"{name}_{'xy'[axis]}{k}")
    s.s.isComputeDeferred = False
    au, av = s.AXES[s.plane]
    for k, (u, v) in enumerate(vals):
        q = [0.0, 0.0, 0.0]
        q[{"XY": 2, "XZ": 1, "YZ": 0}[s.plane]], q[au], q[av] = s.at * CM, u * CM, v * CM
        assert ls[k].startSketchPoint.geometry.distanceTo(s.s.modelToSketchSpace(P3(*q))) / CM < 1e-4, \
            f"{s.name}: corner {k} of {name} is not at {u:.3f}, {v:.3f}"


# ---------------------------------------------------------------- version 3: the wedge
def ZR(y):
    """The height of the tub's top, one plane falling north, at y."""
    return f"(params.wedge_z - ({y} - {W}) * params.wedge_t / 1 mm)"


def YZ(z):
    """Where that plane has height z."""
    return f"({W} + (params.wedge_z - {z}) / params.wedge_t * 1 mm)"


YSTEP = f"({YF} + params.step_t)"
FE = f"({YSTEP} + params.step_gap)"                          # the cover's front edge
TOPZ, LOWZ, RT = "params.front_z", "params.low_z", "params.rail_t"


def wedge_screws():
    """{name: (y, [(name, x, y)])} of the lid screws, a row for each y: their holes start on the falling plane."""
    mids = [(f"front_{k}", f"((params.{a}_x + params.{b}_x) / 2)", WSX) for k, (a, b) in enumerate(zip(OUTPUTS, OUTPUTS[1:]), 1)]
    rows = {"Front": (WSX, [("front_w", WSX, WSX), ("front_e", ESX, WSX)] + mids)}
    for k in (1, 2, 3, 4):
        y = f"params.wscrew_y{k}"
        rows[f"Side{k}"] = (y, [(f"west_{k}", WSX, y), (f"east_{k}", ESX, y)])
    return rows


def wedge_end_screws():
    ends = [(f"{n}_{k}", x, f"params.wend_z{k}") for n, x in (("west", WSX), ("east", ESX)) for k in (1, 2)]
    xs = ("params.panel_screw_x1", "params.panel_screw_x2", f"({X} / 2)", f"({X} - params.panel_screw_x2)", f"({X} - params.panel_screw_x1)")
    return ends + [(f"floor_{k}", x, "params.wfloor_z") for k, x in enumerate(xs, 1)]


def seal_edge_north(body, p):
    """The same broken edge round the opening in the tub's north face: down each side wall's end, along its block's top,
    down the block's side and along the floor's rib. Cuts, not a chamfer feature (Fusion failed on that corner chain);
    an upright cut runs on past the level one it meets."""
    c = body["comp"]
    cw, cd, zb, zr = "params.seal_w", "params.seal_d", BZ, "params.wrib_z"
    xb = f"({W} + params.block_w)"
    for name, at, x, top in (("Wall", f"({zb} - {cw})", W, TOPZ), ("Block", f"({zr} - {cw})", xb, zb)):
        s = Sk(c, f"SealNorth{name}Sketch", at, p)
        for n, e, sg in (("west", x, "-"), ("east", f"({X} - {x})", "+")):
            poly(s, n, [(f"({e} {sg} {cw})", YN), (e, f"({YN} - {cd})"), (e, YN)])
        feature(body, "Pocket", f"SealNorth{name}", s, f"{top} - {at}", Reversed=True)
    for name, x, z, length in (("BlockTopWest", W, zb, "params.block_w"), ("BlockTopEast", f"({X} - {xb})", zb, "params.block_w"),
                               ("Rib", xb, zr, f"{X} - 2 * {xb}")):
        s = Sk(c, f"SealNorth{name}Sketch", x, p, "YZ")
        poly(s, "edge", [(YN, f"({z} - {cw})"), (f"({YN} - {cd})", z), (YN, z)])
        feature(body, "Pocket", f"SealNorth{name}", s, length, Reversed=True)


def create_wedge_tub(root, p):
    """The floor, front and side walls, their top one plane falling north; a step along the front wall's outer edge."""
    body = new_body(root, "Tub")
    c = body["comp"]
    s = Sk(c, "BodySketch", NR, p, "YZ")
    poly(s, "side", [(YF, FZ), (YN, FZ), (YN, ZR(YN)), (YSTEP, ZR(YSTEP)), (YSTEP, TOPZ), (YF, TOPZ)])
    feature(body, "Pad", "Body", s, f"{X} + 2 * {R}")
    s = Sk(c, "CavitySketch", TOPZ, p)
    s.rect("cavity", W, f"({X} - {W})", W, f"{YN} + 1 mm")
    feature(body, "Pocket", "Cavity", s, f"{TOPZ} - {W}")
    upright_radius(body, "CavityRadius", "params.cavity_r", 1e9, [(p["wall"], p["wall"]), (p["outside_x"] - p["wall"], p["wall"])])
    connector(body, p, OUTPUTS, "at13", YF, W, False)
    for name, (y, where) in wedge_screws().items():
        tapped(body, p, f"LidThreads{name}", f"({ZR(y)} + params.tap_up)", where, "params.thread + params.tap_up",
               length="params.thread_len + params.tap_up")
    tapped(body, p, "EndThreads", YN, wedge_end_screws(), "params.thread", "XZ", Reversed=True)
    under_board(body, p)
    s = Sk(c, "EndRibSketch", W, p)
    s.rect("rib", f"({W} + 1 mm)", f"({X} - {W} - 1 mm)", f"({YN} - params.wrib_t)", YN)
    feature(body, "Pad", "EndRib", s, f"params.wrib_z - {W}")
    # The joint's inside edge: round the top (one tangent chain), and round the north face's opening.
    v = p.__getitem__
    x1, w, t = v("outside_x"), v("wall"), v("wedge_t")
    zr = lambda y: v("wedge_z") - (y - w) * t                  # noqa: E731
    xm = x1 / 2 + 5
    seal_chamfer(body, "SealEdgeTop", [([(xm, w, v("wedge_z"))], True)],
                 [(0, (xm, w - 1.5, zr(w - 1.5) - 0.1)), (0, (w - 1.5, 60.0, zr(60) - 0.1)), (0, (x1 - w + 1.5, 60.0, zr(60) - 0.1))])
    seal_edge_north(body, p)
    s = Sk(c, "EndEaseSketch", f"({NR} - 1 mm)", p, "YZ")    # the top's north edge, broken for the cover's corner radius
    ye = f"({YN} - params.end_ease / params.wedge_n * 1 mm)"
    poly(s, "ease", [(ye, ZR(ye)), (ye, TOPZ), (f"({YN} + 1 mm)", TOPZ), (f"({YN} + 1 mm)", f"({ZR(YN)} - params.end_ease)"),
                    (YN, f"({ZR(YN)} - params.end_ease)")])
    feature(body, "Pocket", "EndEase", s, f"{X} + 2 * {R} + 2 mm", Reversed=True)
    return body


def rail():
    """A side rail's section (y, z): the cover over a side wall, from the band down to the low lid, level for a screw."""
    a = f"({A} - 1 mm)"
    level = f"({ZR('params.rail_y0')} + {RT})"
    end = YZ(f"({LOWZ} - {RT})")
    return [(a, f"({ZR(a)} + {RT})"), ("params.rail_y0", level), ("params.rail_y1", level), ("params.rail_y2", f"({ZR('params.rail_y2')} + {RT})"),
            (end, LOWZ), (end, SEAT), (a, SEAT)]


def create_wedge_cover(root, p):
    """The lid and the north wall in one piece, closing the tub's plane like a wedge."""
    body = new_body(root, "Cover")
    c = body["comp"]
    s = Sk(c, "LowPlateSketch", SEAT, p)
    s.rect("plate", NR, XR, FE, YNO)
    feature(body, "Pad", "LowPlate", s, "params.lid_t")
    s = Sk(c, "NorthWallSketch", FZ, p)
    s.rect("wall", NR, XR, YN, YNO)
    feature(body, "Pad", "NorthWall", s, f"{SEAT} - {FZ}")
    s = Sk(c, "FrontBandSketch", SEAT, p)
    s.rect("band", NR, XR, FE, A)
    feature(body, "Pad", "FrontBand", s, "params.front_z - params.low_z + params.lid_t")
    s = Sk(c, "HoodSketch", SEAT, p)
    s.rect("hood", "params.hood_x0", "params.hood_x1", HY0, YNO)
    feature(body, "Pad", "Hood", s, "params.hood_z - params.low_z + params.lid_t")
    for name, x0 in (("West", NR), ("East", f"({X} - 2 * {W})")):
        s = Sk(c, f"Rail{name}Sketch", x0, p, "YZ")
        poly(s, "rail", rail())
        feature(body, "Pad", f"Rail{name}", s, f"{R} + 2 * {W}")
    for name, x0 in (("West", NR), ("East", f"({X} - {W})")):      # down to the plane where it falls under the low lid
        s = Sk(c, f"Skirt{name}Sketch", x0, p, "YZ")
        poly(s, "skirt", [(YZ(SEAT), SEAT), (YN, ZR(YN)), (YN, SEAT)])
        feature(body, "Pad", f"Skirt{name}", s, f"{R} + {W}")
    s = Sk(c, "FrontBandInsideSketch", HI, p)
    s.rrect("inside", W, f"({X} - {W})", W, BY, "params.cavity_r", "params.inside_r")
    feature(body, "Pocket", "FrontBandInside", s, f"{HI} - {W}")
    hood_hollow(body, p, SEAT, f"{HIH} - {SEAT}", YN, f"({YN} - params.relief_r)")
    yc = f"({W} + params.cavity_r)"                           # the wedge: first the front, across the whole width
    s = Sk(c, "WedgeFrontSketch", f"({NR} - 1 mm)", p, "YZ")
    poly(s, "cut", [(YF, ZR(YF)), (yc, ZR(yc)), (yc, FZ), (YF, FZ)])
    feature(body, "Pocket", "WedgeFront", s, f"{X} + 2 * {R} + 2 mm", Reversed=True)
    for name, x0, rev in (("West", W, False), ("East", f"({X} - {W})", True)):       # then over each side wall
        s = Sk(c, f"Wedge{name}Sketch", x0, p, "YZ")
        poly(s, "cut", [(W, ZR(W)), (YN, ZR(YN)), (YN, FZ), (W, FZ)])
        feature(body, "Pocket", f"Wedge{name}", s, f"{W} + {R} + 1 mm", Reversed=rev)
    for name, x0, rev in (("West", f"({W} + params.rail_gap)", False), ("East", f"({X} - {W} - params.rail_gap)", True)):
        s = Sk(c, f"RailGap{name}Sketch", x0, p, "YZ")        # the rail's inner part, beside the wall, stands clear of it
        poly(s, "cut", [(W, ZR(W)), (YZ(SEAT), SEAT), (W, SEAT)])
        feature(body, "Pocket", f"RailGap{name}", s, "params.rail_gap", Reversed=rev)
    s = Sk(c, "RailLeadSketch", BY, p, "XZ")
    h = "0.5 mm"
    for name, x, q in (("west", f"({W} + params.rail_gap)", "+"), ("east", f"({X} - {W} - params.rail_gap)", "-")):
        poly(s, name, [(x, f"({SEAT} - {h})"), (f"({x} {q} (params.rail_lead + {h}))", f"({SEAT} - {h})"), (x, f"({SEAT} + params.rail_lead)")])
    feature(body, "Pocket", "RailLead", s, f"{YZ(f'({SEAT} + params.rail_lead)')} - {BY}")
    receptacles(body, p)
    hood_corners(body, p)
    connector(body, p, T1S, "atm13", YNO, YN, True)
    every = [t for _, where in wedge_screws().values() for t in where]
    holes(body, p, "ScrewHoles", TOPZ, every, "params.clear_d", None, Type=THROUGH)
    holes(body, p, "EndHoles", YN, wedge_end_screws(), "params.clear_d", None, "XZ", Type=THROUGH)
    s = Sk(c, "FrontEaseSketch", yc, p, "YZ")                 # the inside front edge, which passes over the headers
    y0 = f"({W} - params.front_ease / params.wedge_n * 1 mm)"
    poly(s, "ease", [(y0, ZR(y0)), (W, f"({ZR(W)} + params.front_ease)"), (f"({W} + {h})", f"({ZR(W)} + params.front_ease)"),
                    (f"({W} + {h})", f"({ZR(W)} - 1 mm)"), (y0, f"({ZR(y0)} - 1 mm)")])
    feature(body, "Pocket", "FrontEase", s, f"{X} - 2 * {yc}", Reversed=True)
    v = p.__getitem__
    x1, w, yn = v("outside_x"), v("wall"), v("outside_y") - v("wall")
    zn = v("wedge_z") - (yn - w) * v("wedge_t")
    round_edges(body, "EndFillet", [("params.end_fillet", [(-2.0, yn, zn), (x1 + 2.0, yn, zn)])])
    upright_radius(body, "SkirtRadius", "params.inside_r", v("low_z") - v("lid_t") + 0.01, [(w, yn), (x1 - w, yn)])
    outside_rounds(body, p, False)
    return body


# ---------------------------------------------------------------- version 4: the sealed clamshell
YB0, YB1 = f"({W} - params.seal_back)", f"({YN} + params.seal_back)"      # the walls over the board, behind the flange seals


def sealed_screws():
    ys, yf = f"({YN} + params.north_screw)", "(-params.front_screw)"
    mids = [(f"front_{k}", f"((params.{a}_x + params.{b}_x) / 2)", yf) for k, (a, b) in enumerate(zip(OUTPUTS, OUTPUTS[1:]), 1)]
    sides = [(f"{n}_{k}", x, f"params.lid_screw_y{k}") for n, x in (("west", WSX), ("east", ESX)) for k in (1, 2, 3)]
    north = [("corner_w", WSX, ys), ("corner_e", ESX, ys)] + [
        (f"north_{t}{k}", x, ys) for k in (1, 2) for t, x in (("w", f"params.north_x{k}"), ("e", f"({X} - params.north_x{k})"))]
    return [("front_w", WSX, yf), ("front_e", ESX, yf)] + mids + sides + north + [("north_m", "((params.hood_x0 + params.hood_x1) / 2)", ys)]


SPINS = [("west", WSX, "params.pin_y"), ("east", ESX, "params.pin_y")]


def moats(body, p):
    """The recess round each connector and its flange screws, from outside across the joint, for the ring of silicone."""
    for refs, key, at, rev, deep in ((OUTPUTS, "at13", YF, False, "params.moat_d"), (T1S, "atm13", YNO, True, "params.moat_d_t1s")):
        s = Sk(body["comp"], f"MoatSketch_{key}", at, p, "XZ")
        h = f"(params.{key}_holes / 2 + params.moat_m)"
        top = f"(params.{key}_z - params.{key}_near + params.{key}_total + params.moat_hi)"
        for ref in refs:
            s.rrect(ref, f"(params.{ref}_x - {h})", f"(params.{ref}_x + {h})", f"({ZJ} - params.moat_lo)", top, "params.moat_r", "params.moat_r")
        feature(body, "Pocket", f"Moats_{key}", s, deep, Reversed=rev)


def create_sealed_tray(root, p):
    body = new_body(root, "Tray")
    c = body["comp"]
    tray_base(body, p)
    s = Sk(c, "UpperCavitySketch", ZJ, p)
    s.rrect("cavity", W, f"({X} - {W})", YB0, YB1, "params.cavity_r", "params.cavity_r")
    feature(body, "Pocket", "UpperCavity", s, f"{ZJ} - params.back_z")
    tapped(body, p, "ShellThreads", ZJ, sealed_screws(), "params.thread")
    holes(body, p, "PinHoles", ZJ, SPINS, "params.pin_d", "params.pin_h")
    v = p.__getitem__
    xm, zj, y0 = v("outside_x") / 2, v("joint_z"), v("wall") - v("seal_back")
    seal_chamfer(body, "SealEdge", [([(xm, y0, zj)], True)], [(0, (xm, y0 - 1.5, zj - 0.1)), (0, (v("wall") - 1.5, 60.0, zj - 0.1))])
    moats(body, p)
    return body


def create_sealed_shell(root, p):
    body = new_body(root, "Shell")
    c = body["comp"]
    s = Sk(c, "LowBlockSketch", ZJ, p)
    s.rect("block", NR, XR, YF, YNO)
    feature(body, "Pad", "LowBlock", s, f"params.low_z - {ZJ}")
    s = Sk(c, "FrontBandSketch", ZJ, p)
    s.rect("band", NR, XR, YF, A)
    feature(body, "Pad", "FrontBand", s, f"params.front_z - {ZJ}")
    s = Sk(c, "HoodSketch", ZJ, p)
    s.rect("hood", "params.hood_x0", "params.hood_x1", HY0, YNO)
    feature(body, "Pad", "Hood", s, f"params.hood_z - {ZJ}")
    s = Sk(c, "CavitySketch", ZJ, p)
    s.rrect("cavity", W, f"({X} - {W})", YB0, YB1, "params.cavity_r", "params.cavity_r")
    feature(body, "Pocket", "Cavity", s, f"{SEAT} - {ZJ}", Reversed=True)
    s = Sk(c, "FrontBandInsideSketch", ZJ, p)
    s.rrect("inside", W, f"({X} - {W})", YB0, BY, "params.cavity_r", "params.inside_r")
    feature(body, "Pocket", "FrontBandInside", s, f"{HI} - {ZJ}", Reversed=True)
    hood_hollow(body, p, ZJ, f"{HIH} - {ZJ}", YB1, f"({YB1} - params.relief_r)")
    hood_corners(body, p)
    receptacles(body, p)
    open_cutouts(body, p, OUTPUTS, "at13", YF, "params.front_wall_t")
    open_cutouts(body, p, T1S, "atm13", YN, "params.north_wall_t")
    holes(body, p, "ScrewHoles", "params.front_z", sealed_screws(), "params.clear_d", None, Type=THROUGH)
    s = Sk(c, "PinHolesSketch", ZJ, p)
    for n, x, y in SPINS:
        s.circle(n, x, y, "params.pin_d")
    feature(body, "Pocket", "PinHoles", s, "params.pin_h", Reversed=True)
    moats(body, p)
    outside_rounds(body, p, False)
    return body


BODIES = BODIES or {"wedge": {"Tub": create_wedge_tub, "Cover": create_wedge_cover},
                    "sealed": {"Tray": create_sealed_tray, "Shell": create_sealed_shell}}.get(CASE)       # else model_oring.py's
