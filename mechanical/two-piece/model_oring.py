# Version 5, the wedge with an O-ring (2026-12-16). Not run on its own: build.py appends it after model_liquid.py, whose
# helpers and version 3's shared pieces it uses. Figures: variants.py's WEDGE_ORING and slopes().
def Z2(y):
    """The height of the tub's top north of the bend, its gentler slope; south of it, ZR()."""
    return f"(params.bend_z - ({y} - params.bend_y) * params.wedge_t2 / 1 mm)"


def YZ2(z):
    return f"(params.bend_y + (params.bend_z - {z}) / params.wedge_t2 * 1 mm)"


GDP = "params.groove_d"
BEND = ("params.bend_y", "params.bend_z")


def tub_section(y0):
    """The tub's side in section (y, z) from y0 to its north face: the two slopes, rounded where they meet and over the
    north edge, so the cord can follow. The cover's seat is cut with the same section."""
    return ([(y0, FZ), (YN, FZ), (YN, Z2(YN)), BEND, (y0, ZR(y0))],
            {2: ("params.knee_r", 1, "params.knee_cz"), 3: ("params.bend_r", 0, "params.bend_cy", "params.bend_cz")})


def oring_screws():
    """As wedge_screws(), on the other versions' screw lines: {name: (height there, [(name, x, y)])}."""
    mids = [(f"front_{k}", f"((params.{a}_x + params.{b}_x) / 2)", NS) for k, (a, b) in enumerate(zip(OUTPUTS, OUTPUTS[1:]), 1)]
    rows = {"Front": (ZR(NS), [("front_w", NS, NS), ("front_e", XS, NS)] + mids)}
    for k in (1, 2, 3, 4):
        y = f"params.wscrew_y{k}"
        rows[f"Side{k}"] = ((ZR if k < 3 else Z2)(y), [(f"west_{k}", NS, y), (f"east_{k}", XS, y)])
    return rows


def cut_to_slope(body, p, name, s, plane):
    """Cut the sketch's regions straight down to a plane."""
    s.s.isComputeDeferred = False
    assert s.s.isFullyConstrained, f"{s.name} is not fully constrained"
    profs = adsk.core.ObjectCollection.create()
    for pr in s.s.profiles:
        profs.add(pr)
    ext = body["comp"].features.extrudeFeatures
    inp = ext.createInput(profs, FEAT.CutFeatureOperation)
    inp.setOneSideExtent(adsk.fusion.ToEntityExtentDefinition.create(plane, False), direction(s, (0, 0, -1)))
    inp.participantBodies = [body["body"]]
    f = ext.add(inp)
    f.name = name
    s.s.isVisible = False


def create_wo_tub(root, p):
    body = new_body(root, "Tub")
    c = body["comp"]
    s = Sk(c, "BodySketch", NR, p, "YZ")
    s.filleted("side", *tub_section(YF), safe=True)
    feature(body, "Pad", "Body", s, f"{X} + 2 * {R}")
    s = Sk(c, "StepSketch", "params.low_z", p)                # the step along the front wall's outer edge
    s.rect("step", NR, XR, YF, YSTEP)
    feature(body, "Pad", "Step", s, f"{TOPZ} - params.low_z")
    s = Sk(c, "CavitySketch", TOPZ, p)
    s.rect("cavity", W, f"({X} - {W})", W, f"{YN} + 1 mm")
    feature(body, "Pocket", "Cavity", s, f"{TOPZ} - {W}")
    upright_radius(body, "CavityRadius", "params.cavity_r", 1e9, [(p["wall"], p["wall"]), (p["outside_x"] - p["wall"], p["wall"])])
    # The groove on the front and round its two corners: square down to a plane groove_d under the first slope.
    y0 = -4.0
    n1 = (1 + p["wedge_t"] ** 2) ** 0.5
    near = lambda g: abs((y0 * CM - g.origin.y) * g.normal.y + ((p["wedge_z"] - (y0 - p["wall"]) * p["wedge_t"]) * CM - g.origin.z) * g.normal.z)     # noqa: E731
    top = [f for f in c.bRepBodies.item(0).faces if f.geometry.surfaceType == adsk.core.SurfaceTypes.PlaneSurfaceType
           and abs(abs(f.geometry.normal.z) - 1 / n1) < 1e-5 and abs(f.geometry.normal.x) < 1e-6 and near(f.geometry) < 1e-5]
    assert len(top) == 1, f"{len(top)} faces on the first slope"
    ci = c.constructionPlanes.createInput()
    ci.setByOffset(top[0], VI(f"-{fx(GDP)}"))
    under = c.constructionPlanes.add(ci)
    under.name, under.isLightBulbOn = "GrooveFloorPlane", False
    u0 = f"({W} + params.cavity_r)"
    s = Sk(c, "GrooveCornersSketch", TOPZ, p)
    s.sector("west", u0, u0, GRI, GRO, 2)
    s.sector("east", f"({X} - {u0})", u0, GRI, GRO, 3)
    cut_to_slope(body, p, "GrooveCorners", s, under)
    s = Sk(c, "GrooveFrontSketch", TOPZ, p)
    s.rect("run", u0, f"({X} - {u0})", GO, GI)
    cut_to_slope(body, p, "GrooveFront", s, under)
    over, yd = f"({TOPZ} + 1 mm)", f"({YN} - {GDP})"          # along each side, over the bend and the north edge
    pts = [(u0, over), (u0, "params.gfront_z"), ("params.gbend_y", "params.gbend_z"), (yd, "params.gend_z"), (yd, END_CZ),
           (f"({YN} + 1 mm)", END_CZ), (f"({YN} + 1 mm)", over)]
    rounds = {2: (f"(params.bend_r + {GDP})", 0, "params.bend_cy", "params.bend_cz"), 3: (f"(params.knee_r - {GDP})", 1, "params.knee_cz")}
    for name, x0, rev in (("West", GI, False), ("East", f"({X} - {GI})", True)):
        s = Sk(c, f"GrooveSide{name}Sketch", x0, p, "YZ")
        s.filleted("groove", pts, rounds, safe=True)
        feature(body, "Pocket", f"GrooveSide{name}", s, GW, Reversed=rev)
    connector(body, p, OUTPUTS, "at13", YF, W, False)
    for name, (z, where) in oring_screws().items():
        tapped(body, p, f"LidThreads{name}", f"({z} + params.tap_up)", where, "params.thread + params.tap_up",
               length="params.thread_len + params.tap_up")
    tapped(body, p, "EndThreads", YN, end_screws(), "params.thread", "XZ", Reversed=True)
    under_board(body, p)
    s = Sk(c, "EndRibSketch", W, p)                           # the north end as version 1's
    s.rect("rib", f"({W} + 1 mm)", f"({X} - {W} - 1 mm)", f"({YN} - params.end_rib_t)", YN)
    feature(body, "Pad", "EndRib", s, f"params.end_rib_z - {W}")
    s = Sk(c, "GrooveEndCornersSketch", YN, p, "XZ")
    s.sector("west", END_CX, END_CZ, "params.end_r", f"(params.end_r + {GW})", 2)
    s.sector("east", f"({X} - {END_CX})", END_CZ, "params.end_r", f"(params.end_r + {GW})", 3)
    feature(body, "Pocket", "GrooveEndCorners", s, GDP, Reversed=True)
    s = Sk(c, "GrooveEndSketch", YN, p, "XZ")
    s.rect("run", END_CX, f"({X} - {END_CX})", f"({END_ZI} - {GW})", END_ZI)
    feature(body, "Pocket", "GrooveEnd", s, GDP, Reversed=True)
    return body


def create_wo_cover(root, p):
    """Version 3's cover on the two slopes, its north corner rounded over the tub's edge."""
    body = new_body(root, "Cover")
    c = body["comp"]
    whole, h = f"{X} + 2 * {R} + 2 mm", "0.5 mm"
    for name, at, x0, x1, y0, y1, height in (
            ("LowPlate", SEAT, NR, XR, FE, YNO, "params.lid_t"), ("NorthWall", FZ, NR, XR, YN, YNO, f"{SEAT} - {FZ}"),
            ("FrontBand", SEAT, NR, XR, FE, A, "params.front_z - params.low_z + params.lid_t"),
            ("Hood", SEAT, "params.hood_x0", "params.hood_x1", HY0, YNO, "params.hood_z - params.low_z + params.lid_t")):
        s = Sk(c, f"{name}Sketch", at, p)
        s.rect("box", x0, x1, y0, y1)
        feature(body, "Pad", name, s, height)
    a, level = f"({A} - 1 mm)", f"({ZR('params.rail_y0')} + {RT})"
    end = YZ2(f"({LOWZ} - {RT})")
    rail = [(a, f"({ZR(a)} + {RT})"), ("params.rail_y0", level), ("params.rail_y1", level), (BEND[0], f"({BEND[1]} + {RT})"),
            (end, LOWZ), (end, SEAT), (a, SEAT)]
    for name, x0 in (("West", NR), ("East", f"({X} - 2 * {W})")):
        s = Sk(c, f"Rail{name}Sketch", x0, p, "YZ")
        poly(s, "rail", rail)
        feature(body, "Pad", f"Rail{name}", s, f"{R} + 2 * {W}")
    foot = "(params.end_z - params.knee_r)"                    # the skirts go down past the tub's round at the north end
    s = Sk(c, "SkirtSketch", foot, p)
    for n, x0, x1 in (("west", NR, W), ("east", f"({X} - {W})", XR)):
        s.rect(n, x0, x1, f"({YZ2(SEAT)} - 3 mm)", YN)
    feature(body, "Pad", "Skirts", s, f"{SEAT} - {foot}")
    s = Sk(c, "FrontBandInsideSketch", HI, p)
    s.rrect("inside", W, f"({X} - {W})", W, BY, "params.cavity_r", "params.inside_r")
    feature(body, "Pocket", "FrontBandInside", s, f"{HI} - {W}")
    hood_hollow(body, p, SEAT, f"{HIH} - {SEAT}", YN, f"({YN} - params.relief_r)")
    yc = f"({W} + params.cavity_r)"
    s = Sk(c, "SeatFrontSketch", f"({NR} - 1 mm)", p, "YZ")
    poly(s, "cut", [(YF, ZR(YF)), (yc, ZR(yc)), (yc, FZ), (YF, FZ)])
    feature(body, "Pocket", "SeatFront", s, whole, Reversed=True)
    for name, x0, rev in (("West", W, False), ("East", f"({X} - {W})", True)):
        s = Sk(c, f"Seat{name}Sketch", x0, p, "YZ")
        s.filleted("seat", *tub_section(W), safe=True)
        feature(body, "Pocket", f"Seat{name}", s, f"{W} + {R} + 1 mm", Reversed=rev)
    for name, x0, rev in (("West", f"({W} + params.rail_gap)", False), ("East", f"({X} - {W} - params.rail_gap)", True)):
        s = Sk(c, f"RailGap{name}Sketch", x0, p, "YZ")
        poly(s, "cut", [(W, ZR(W)), BEND, (YZ2(SEAT), SEAT), (W, SEAT)])
        feature(body, "Pocket", f"RailGap{name}", s, "params.rail_gap", Reversed=rev)
    s = Sk(c, "RailLeadSketch", BY, p, "XZ")
    for name, x, q in (("west", f"({W} + params.rail_gap)", "+"), ("east", f"({X} - {W} - params.rail_gap)", "-")):
        poly(s, name, [(x, f"({SEAT} - {h})"), (f"({x} {q} (params.rail_lead + {h}))", f"({SEAT} - {h})"), (x, f"({SEAT} + params.rail_lead)")])
    feature(body, "Pocket", "RailLead", s, f"{YZ2(f'({SEAT} + params.rail_lead)')} - {BY}")
    receptacles(body, p)
    hood_corners(body, p)
    connector(body, p, T1S, "atm13", YNO, YN, True)
    holes(body, p, "ScrewHoles", TOPZ, [t for _, where in oring_screws().values() for t in where], "params.clear_d", None, Type=THROUGH)
    holes(body, p, "EndHoles", YN, end_screws(), "params.clear_d", None, "XZ", Type=THROUGH)
    s = Sk(c, "FrontEaseSketch", yc, p, "YZ")
    y0 = f"({W} - params.front_ease / params.wedge_n * 1 mm)"
    poly(s, "ease", [(y0, ZR(y0)), (W, f"({ZR(W)} + params.front_ease)"), (f"({W} + {h})", f"({ZR(W)} + params.front_ease)"),
                     (f"({W} + {h})", f"({ZR(W)} - 1 mm)"), (y0, f"({ZR(y0)} - 1 mm)")])
    feature(body, "Pocket", "FrontEase", s, f"{X} - 2 * {yc}", Reversed=True)
    x1, w, yn = p["outside_x"], p["wall"], p["outside_y"] - p["wall"]
    upright_radius(body, "SkirtRadius", "params.inside_r", p["low_z"] - p["lid_t"] + 0.01, [(w, yn), (x1 - w, yn)])
    outside_rounds(body, p, False)
    return body


BODIES = BODIES or {"wedge_oring": {"Tub": create_wo_tub, "Cover": create_wo_cover}}[CASE]
