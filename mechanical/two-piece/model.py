# The two-piece cases' Fusion model (2026-12-16). Not run on its own: build.py appends this file to
# mechanical/fusion/model.py, whose sketch helpers, shared expressions, parameter writing and export it uses, and
# replaces that file's BODIES. CASE is put in by build.py. Frame, units and naming as there; what is here differs from
# the three-piece case only as README.md lists. variants.py holds the parameters.
CASE = "__CASE__"
YJ = YN                                               # noqa: F821  nothing stands north of the lower piece's own face
HY0 = "params.hood_y0"
END_ZI = f"(params.end_rib_z - {GL})"                 # the end groove's inner edge over the floor
END_CZ = f"({END_ZI} + params.end_r)"                 # its corners' centres
END_CX = f"({GI} + params.end_r)"
ZJ = "params.joint_z"


def side_profile():
    """A side wall's top in section (y, z) from under the band to its north end, knees rounded (Sk.filleted): the wall
    itself, closed below; its north end drops to the bottom of the case."""
    low = f"({A} + {RS})"
    pts = [(f"({A} - params.knee_m)", FZ), (f"({A} - params.knee_m)", HI), (A, HI), (low, SEAT), (YN, SEAT), (YN, FZ)]
    return pts, {2: ("params.knee_r", 0, f"({A} - params.knee_t_side)"), 3: ("params.knee_r", 0, f"({low} + params.knee_t_side)"),
                 4: ("params.knee_r", 1, f"({SEAT} - params.knee_r)")}


def cover_lid_screws():
    s4 = [(f"{n}_4", x, "params.lid_screw_y4") for n, x in (("west", NS), ("east", XS))]
    return lid_screws("hi"), lid_screws("low") + s4


def end_screws():
    """(name, x, z) of the screws through the cover's north wall: two into each side wall's end, five into the floor."""
    ends = [(f"{n}_{k}", x, f"params.end_screw_z{k}") for n, x in (("west", NS), ("east", XS)) for k in (1, 2)]
    xs = ("params.panel_screw_x1", "params.panel_screw_x2", f"({X} / 2)", f"({X} - params.panel_screw_x2)", f"({X} - params.panel_screw_x1)")
    return ends + [(f"floor_{k}", x, "params.floor_screw_z") for k, x in enumerate(xs, 1)]


def create_cover_tub(root, p):
    body = new_body(root, "Tub")
    c = body["comp"]
    s = Sk(c, "BlockSketch", FZ, p)
    s.rect("block", NR, XR, YF, f"({A} - params.knee_m)")
    feature(body, "Pad", "Block", s, f"{HI} - {FZ}")
    s = Sk(c, "FloorSketch", FZ, p)                          # the floor and walls north of the band, the walls' tops
    s.rect("floor", NR, XR, f"({A} - params.knee_m - 1 mm)", YN)      # added by their section below
    feature(body, "Pad", "Floor", s, f"{W} - {FZ}")
    for name, x0, length in (("SideWest", NR, f"{R} + {W}"), ("SideEast", f"({X} - {W})", f"{W} + {R}")):
        s = Sk(c, f"{name}Sketch", x0, p, "YZ")
        s.filleted("side", *side_profile())
        feature(body, "Pad", name, s, length)
    s = Sk(c, "CavitySketch", HI, p)
    s.rect("cavity", W, f"({X} - {W})", W, f"{YN} + 1 mm")
    feature(body, "Pocket", "Cavity", s, f"{HI} - {W}")
    connector(body, p, OUTPUTS, "at13", YF, W, False)
    hi, low = cover_lid_screws()
    tapped(body, p, "LidThreadsHigh", HI, hi, "params.thread")
    tapped(body, p, "LidThreadsLow", SEAT, low, "params.thread")
    tapped(body, p, "EndThreads", YN, end_screws(), "params.thread", "XZ", Reversed=True)
    upright_radius(body, "CavityRadius", "params.cavity_r", 1e9,
                   [(p["wall"], p["wall"]), (p["outside_x"] - p["wall"], p["wall"])])
    under_board(body, p)
    s = Sk(c, "EndRibSketch", W, p)                          # across the floor's north end, for the groove in its face
    s.rect("rib", f"({W} + 1 mm)", f"({X} - {W} - 1 mm)", f"({YN} - params.end_rib_t)", YN)
    feature(body, "Pad", "EndRib", s, f"params.end_rib_z - {W}")
    # The O-ring's groove, one loop: the front and its corners level under the band, each side wall's top over the
    # slope and the north end's knee and down the end face, round the bottom corners and across the floor's rib.
    s = Sk(c, "GrooveFrontSketch", HI, p)
    s.rrect("outer", GO, f"({X} - {GO})", GO, f"({YN} + {GL} + {GW})", GRO, GRO)
    s.rrect("inner", GI, f"({X} - {GI})", GI, f"({YN} + {GL})", GRI, GRI)
    feature(body, "Pocket", "GrooveFront", s, "params.groove_d", ring=True)
    gd, gk = "params.groove_d", "params.groove_k_side"
    low_y = f"({A} + {RS})"
    u0 = f"({W} + params.cavity_r)"
    pts = [(u0, f"({HI} + 1 mm)"), (u0, f"({HI} - {gd})"), (f"({A} - {gk})", f"({HI} - {gd})"), (f"({low_y} - {gk})", f"({SEAT} - {gd})"),
           (f"({YN} - {gd})", f"({SEAT} - {gd})"), (f"({YN} - {gd})", END_CZ), (f"({YN} + 1 mm)", END_CZ), (f"({YN} + 1 mm)", f"({HI} + 1 mm)")]
    rounds = {2: (f"(params.knee_r - {gd})", 0, f"({A} - params.knee_t_side)"),
              3: (f"(params.knee_r + {gd})", 0, f"({low_y} + params.knee_t_side)"), 4: (f"(params.knee_r - {gd})", 1, f"({SEAT} - params.knee_r)")}
    for name, x0, rev in (("West", GI, False), ("East", f"({X} - {GI})", True)):
        s = Sk(c, f"GrooveSide{name}Sketch", x0, p, "YZ")
        s.filleted("groove", pts, rounds)
        feature(body, "Pocket", f"GrooveSide{name}", s, GW, Reversed=rev)
    s = Sk(c, "GrooveEndCornersSketch", YN, p, "XZ")
    s.sector("west", END_CX, END_CZ, "params.end_r", f"(params.end_r + {GW})", 2)
    s.sector("east", f"({X} - {END_CX})", END_CZ, "params.end_r", f"(params.end_r + {GW})", 3)
    feature(body, "Pocket", "GrooveEndCorners", s, gd, Reversed=True)
    s = Sk(c, "GrooveEndSketch", YN, p, "XZ")
    s.rect("run", END_CX, f"({X} - {END_CX})", f"({END_ZI} - {GW})", END_ZI)
    feature(body, "Pocket", "GrooveEnd", s, gd, Reversed=True)
    return body


def hood_hollow(body, p, at, depth, y_end=YN, y_main=None):
    """The hood's hollow from below, to the north wall; beside the T1S flanges its side walls are cut back relief_x
    over relief_y, so that corner can have a radius a cutter makes (relief_r) and still miss the flange seals.
    y_main: where the hollow itself ends, short of the relief's rounds for versions 3 and 4 (in 1 and 2 it runs to the
    wall and leaves a 0.5 mm sharp corner there)."""
    c = body["comp"]
    s = Sk(c, "HoodInsideSketch", at, p)
    s.rect("inside", HX0, HX1, f"({HY0} + params.riser_t)", y_main or y_end)
    feature(body, "Pocket", "HoodInside", s, depth, Reversed=True)
    s = Sk(c, "HoodReliefSketch", at, p)
    s.rrect("relief", f"({HX0} - params.relief_x)", f"({HX1} + params.relief_x)", f"({y_end} - params.relief_y)", y_end,
            "params.relief_r", "params.relief_r")
    feature(body, "Pocket", "HoodRelief", s, depth, Reversed=True)


def hood_corners(body, p):
    y = p["hood_y0"] + p["riser_t"]
    upright_radius(body, "HoodInsideRadius", "params.inside_r", p["hood_z"] - p["lid_t"] + 0.01,
                   [(p["hood_x0"] + p["riser_t"], y), (p["hood_x1"] - p["riser_t"], y)])


def receptacles(body, p):
    """The four receptacles' pads, holes and blind threads, as the three-piece lid has them."""
    c = body["comp"]
    s = Sk(c, "ReceptaclePadSketch", SEAT, p)
    for ref in RECEPTACLES:
        h = "(params.rec_square / 2 + params.boss_d / 2)"
        s.rrect(ref, f"(params.{ref}_x - {h})", f"(params.{ref}_x + {h})", f"(params.{ref}_y - {h})",
                f"(params.{ref}_y + {h})", "(params.boss_d / 2)", "(params.boss_d / 2)")
    feature(body, "Pad", "ReceptaclePads", s, "params.boss_h", Reversed=True)
    s = Sk(c, "ReceptacleHoleSketch", "params.low_z", p)
    for ref in RECEPTACLES:
        s.circle(ref, f"params.{ref}_x", f"params.{ref}_y", "params.rec_d")
    feature(body, "Pocket", "ReceptacleHoles", s, Type=THROUGH)
    where = [(f"{ref}_{ty}{tx}", f"(params.{ref}_x {sx} params.rec_square / 2)", f"(params.{ref}_y {sy} params.rec_square / 2)")
             for ref in RECEPTACLES for sx, tx in (("-", "w"), ("+", "e")) for sy, ty in (("-", "s"), ("+", "n"))]
    tapped(body, p, "ReceptacleThreads", "params.low_z", where, "params.rec_hole")


def outside_rounds(body, p, slopes):
    """The lid's outside rounds as the three-piece lid has them (lid_rounds()), without the slopes beside the hood,
    which only carried the gasket, and for the shell without the side walls' either."""
    X_, W_, R_, A_ = p["outside_x"], p["wall"], p["rim"], p["front_y1"]
    RS_, HP_, TOP_, LOW_ = p["slope_side_run"], p["hip_run"], p["front_z"], p["low_z"]
    hx0, hx1, hy0 = p["hood_x0"], p["hood_x1"], p["hood_y0"]
    yno, mid = p["outside_y"] - W_ + p["north_wall_t"], (TOP_ + LOW_) / 2
    ym = (hy0 + yno) / 2 + 3
    pts = [(X_ / 2, A_, TOP_), (hx0, ym, TOP_), (hx1, ym, TOP_), ((hx0 + hx1) / 2 + 5, hy0, TOP_), (hx0, hy0, mid), (hx1, hy0, mid),
           (X_ / 2, A_, LOW_), (hx0, ym, LOW_), (hx1, ym, LOW_), ((hx0 + hx1) / 2 + 5, hy0, LOW_)]
    sets = [("params.top_round_r", pts)]
    if slopes:
        pts += [(2 * W_ + HP_ / 2, A_, mid), (X_ - 2 * W_ - HP_ / 2, A_, mid)]
        knees = [((-R_ + 2 * W_) / 2, A_, TOP_), (X_ + (R_ - 2 * W_) / 2, A_, TOP_),
                 ((-R_ + 2 * W_) / 2, A_ + RS_, LOW_), (X_ + (R_ - 2 * W_) / 2, A_ + RS_, LOW_)]
        sets.insert(0, ("params.lid_knee_r", knees))
    round_edges(body, "TopRounds", sets, chain=True)


def side_cones(body, p):
    """The quarter cones that end the side walls' sloped blocks (block_cones()'s first two)."""
    comp = body["comp"]
    for name, cx, su in (("SideWest", f"(2 * {W})", 1), ("SideEast", f"({X} - 2 * {W})", -1)):
        base = Sk(comp, f"Cone{name}BaseSketch", "params.low_z", p)
        prof = base.quarter("base", cx, A, "params.hip_run", RS, su, 1)
        tip = Sk(comp, f"Cone{name}ApexSketch", "params.front_z", p)
        apex = tip.point("apex", cx, A)
        tip.s.isComputeDeferred = False
        li = comp.features.loftFeatures.createInput(FEAT.JoinFeatureOperation)
        li.loftSections.add(prof)
        li.loftSections.add(apex)
        li.isSolid = True
        comp.features.loftFeatures.add(li).name = f"Cone{name}"
        base.s.isVisible = tip.s.isVisible = False


def create_cover(root, p):
    """Option 1's cover: the lid and the north wall in one piece."""
    body = new_body(root, "Cover")
    c = body["comp"]
    s = Sk(c, "LowPlateSketch", SEAT, p)
    s.rect("plate", NR, XR, YF, YNO)
    feature(body, "Pad", "LowPlate", s, "params.lid_t")
    s = Sk(c, "NorthWallSketch", FZ, p)
    s.rect("wall", NR, XR, YN, YNO)
    feature(body, "Pad", "NorthWall", s, f"{SEAT} - {FZ}")
    s = Sk(c, "FrontBandSketch", SEAT, p)
    s.rect("band", NR, XR, YF, A)
    feature(body, "Pad", "FrontBand", s, "params.front_z - params.low_z + params.lid_t")
    s = Sk(c, "HoodSketch", SEAT, p)
    s.rect("hood", "params.hood_x0", "params.hood_x1", HY0, YNO)
    feature(body, "Pad", "Hood", s, "params.hood_z - params.low_z + params.lid_t")
    s = Sk(c, "FrontBandInsideSketch", HI, p)
    s.rect("inside", f"{NR} - 1 mm", f"{XR} + 1 mm", f"{YF} - 1 mm", BY)
    feature(body, "Pocket", "FrontBandInside", s, "params.front_z - params.low_z")
    hood_hollow(body, p, SEAT, f"{HIH} - {SEAT}")
    for name, x0 in (("West", NR), ("East", f"({X} - 2 * {W})")):     # the lid's block over each side wall's slope
        s = Sk(c, f"SlopeBlock{name}Sketch", x0, p, "YZ")
        s.poly("block", strip(A, "+", RS))
        feature(body, "Pad", f"SlopeBlock{name}", s, f"{R} + 2 * {W}")
    side_cones(body, p)
    receptacles(body, p)
    # Locating lip, along the two side walls (the three-piece lid's, less its north runs: the north wall is here).
    g, lt = "params.lip_gap", "params.lip_t"
    s = Sk(c, "LipSidesSketch", SEAT, p)
    s.rect("west", f"({W} + {g})", f"({W} + {g} + {lt})", f"({BY} + 2 * {W})", f"({YN} - params.lip_stop)")
    s.rect("east", f"({X} - {W} - {g} - {lt})", f"({X} - {W} - {g})", f"({BY} + 2 * {W})", f"({YN} - params.lip_stop)")
    feature(body, "Pad", "LipSides", s, "params.lip_h", Reversed=True)
    seat = p["low_z"] - p["lid_t"]
    xo = p["wall"] + p["lip_gap"]
    edges = adsk.core.ObjectCollection.create()
    for x in (xo, p["outside_x"] - xo):
        edges.add(edge_through(body, (x, 70.0, seat - p["lip_h"])))
    ch = c.features.chamferFeatures
    inp = ch.createInput2()
    inp.chamferEdgeSets.addEqualDistanceChamferEdgeSet(edges, VI("lip_chamfer"), False)
    ch.add(inp).name = "LipLeadIn"
    # The seat over each side wall: filled down under the band, and into the corner at the north wall, then cut to the
    # wall's own section, so cover and tub meet metal to metal all along the O-ring.
    s = Sk(c, "KneeFillSketch", SEAT, p)
    s.rect("west", NR, W, f"({A} - params.knee_m)", BY)
    s.rect("east", f"({X} - {W})", XR, f"({A} - params.knee_m)", BY)
    feature(body, "Pad", "KneeFill", s, f"{HI} - {SEAT}")
    s = Sk(c, "EndKneeFillSketch", SEAT, p)
    s.rect("west", NR, W, f"({YN} - params.knee_r)", f"({YN} + 1 mm)")
    s.rect("east", f"({X} - {W})", XR, f"({YN} - params.knee_r)", f"({YN} + 1 mm)")
    feature(body, "Pad", "EndKneeFill", s, "params.knee_r", Reversed=True)
    for name, x_wall in (("West", NR), ("East", f"({X} - {W})")):
        s = Sk(c, f"SeatSide{name}Sketch", x_wall, p, "YZ")
        s.filleted("seat", *side_profile())
        feature(body, "Pocket", f"SeatSide{name}", s, f"{W} + {R}", Reversed=True)
    hood_corners(body, p)
    # The T1S cutouts, t1s_drop deeper, for the cover's last `ride` down; the north wall's screw slots the same way.
    connector(body, p, T1S, "atm13", YNO, YN, True)
    s = Sk(c, "CutoutDropSketch", YN, p, "XZ")
    z = "(params.atm13_z - params.atm13_near)"
    for ref in T1S:
        s.rrect(ref, f"(params.{ref}_x - params.atm13_w / 2)", f"(params.{ref}_x + params.atm13_w / 2)", f"({z} - params.t1s_drop)",
                f"({z} + params.atm13_full - 2 mm)", "params.atm13_corner", "params.cutout_small_r")
    feature(body, "Pocket", "CutoutDrop", s, Type=THROUGH)
    hi, low = cover_lid_screws()
    holes(body, p, "ScrewHoles", "params.front_z", hi + low, "params.clear_d", None, Type=THROUGH)
    r = "(params.clear_d / 2)"                                # each slot: a hole at either end and the strip between
    for k, dz in (("High", ""), ("Low", " - params.ride")):
        holes(body, p, f"EndSlots{k}", YN, [(n, x, f"({z}{dz})") for n, x, z in end_screws()], "params.clear_d", None, "XZ", Type=THROUGH)
    s = Sk(c, "EndSlotSketch", YN, p, "XZ")
    for n, x, z in end_screws():
        s.rect(n, f"({x} - {r})", f"({x} + {r})", f"({z} - params.ride)", z)
    feature(body, "Pocket", "EndSlots", s, Type=THROUGH)
    outside_rounds(body, p, True)
    return body


# ---------------------------------------------------------------- option 2: tray and shell
def shell_screws():
    """(name, x, y) of the screws down through the shell's walls into the tray."""
    north = [("corner_w", NS, YS), ("corner_e", XS, YS)] + [
        (f"north_{t}{k}", x, YS) for k in (1, 2) for t, x in (("w", f"params.north_x{k}"), ("e", f"({X} - params.north_x{k})"))]
    return lid_screws("hi") + lid_screws("low") + north + [("north_m", "((params.hood_x0 + params.hood_x1) / 2)", YS)]


PINS = [("west", NS, "params.pin_y"), ("east", XS, "params.pin_y")]


def tray_base(body, p):
    """The lower piece without its joint: the floor, what stands on it under the board, and a rim to the joint."""
    c = body["comp"]
    s = Sk(c, "BlockSketch", FZ, p)
    s.rect("block", NR, XR, YF, YNO)
    feature(body, "Pad", "Block", s, f"{ZJ} - {FZ}")
    s = Sk(c, "CavitySketch", ZJ, p)
    s.rrect("cavity", W, f"({X} - {W})", W, YN, "params.cavity_r", "params.cavity_r")
    feature(body, "Pocket", "Cavity", s, f"{ZJ} - {W}")
    lw, r = "params.ledge_w", "(params.board_r - params.ledge_w)"
    s = Sk(c, "LedgeSketch", W, p)                                    # a ring under the board's whole edge
    s.rrect("outer", W, f"({X} - {W})", W, YN, "params.cavity_r", "params.cavity_r")
    s.rrect("inner", f"(params.board_x0 + {lw})", f"(params.board_x1 - {lw})", f"(params.board_y0 + {lw})", f"(params.board_y1 - {lw})", r, r)
    feature(body, "Pad", "Ledge", s, f"{BZ} - {W}", ring=True)
    bw = "params.block_w"                                             # the side blocks, to the north ledge
    yt, yb, r2, yn = "params.block_top", "params.block_foot", "params.block_fillet", f"(params.board_y1 - {lw} + 1 mm)"
    s = Sk(c, "SideBlocksSketch", W, p)
    s.scurve("west", f"({W} + 0.5 mm)", f"({W} + {bw})", yn, yt, f"(params.board_x0 + {lw})", yb, r2)
    s.scurve("east", f"({X} - {W} - 0.5 mm)", f"({X} - {W} - {bw})", yn, yt, f"(params.board_x1 - {lw})", yb, r2)
    feature(body, "Pad", "SideBlocks", s, f"{BZ} - {W}")
    yl = p["board_y1"] - p["ledge_w"]
    upright_radius(body, "SideBlockNorthRadius", "params.block_r", p["board_z0"] + 0.01,
                   [(p["wall"] + p["block_w"], yl), (p["outside_x"] - p["wall"] - p["block_w"], yl)])
    tapped(body, p, "StandoffThreads", BZ, [(ref, f"params.{ref}_x", f"params.{ref}_y") for ref in MOUNTS],
           "params.m3_depth", thread=M3_THREAD, length="params.m3_thread", drill="2.5 mm")
    s = Sk(c, "PillarSketch", W, p)
    for u in SWITCHES:
        x, y = f"params.{u}_x", f"params.{u}_y"
        s.rect(u, f"({x} - params.pillar_w / 2)", f"({x} + params.pillar_w / 2)", f"({y} - params.pillar_l / 2)", f"({y} + params.pillar_l / 2)")
    feature(body, "Pad", "Pillars", s, f"params.pillar_top - {W}")
    s = Sk(c, "HeatPadSketch", W, p)
    y0 = f"(params.board_y0 + {lw})"
    for u in SWITCHES:
        x = f"params.{u}_x"
        s.rect(f"{u}_w", f"({x} + params.hpw_x0)", f"({x} + params.hpw_x1)", y0, "params.hpw_y1")
        s.rect(f"{u}_e", f"({x} + params.hpe_x0)", f"({x} + params.hpe_x1)", y0, "params.hpe_y1")
    feature(body, "Pad", "HeatPads", s, f"{BZ} - params.heat_pad_t - {W}")


def create_tray(root, p):
    """Option 2's lower piece."""
    body = new_body(root, "Tray")
    c = body["comp"]
    tray_base(body, p)
    tapped(body, p, "ShellThreads", ZJ, shell_screws(), "params.thread")
    holes(body, p, "PinHoles", ZJ, PINS, "params.pin_d", "params.pin_h")
    s = Sk(c, "GrooveSketch", ZJ, p)                                  # the O-ring: one flat loop
    s.rrect("outer", GO, f"({X} - {GO})", GO, f"({YN} + {GL} + {GW})", GRO, GRO)
    s.rrect("inner", GI, f"({X} - {GI})", GI, f"({YN} + {GL})", GRI, GRI)
    feature(body, "Pocket", "Groove", s, "params.groove_d", ring=True)
    return body


def open_cutouts(body, p, refs, key, at, depth):
    """The wall connectors' cutouts and flange-screw holes as connector() makes them, but only `depth` deep, through
    their own wall (the shell has a wall opposite and the hood between), and each slot carried down to the joint with
    straight sides: the shell comes down over the shrouds."""
    c, z = body["comp"], f"params.{key}_z"
    lo, b, t = (f"({z} - params.{key}_near)", f"({z} - params.{key}_near + params.{key}_full)", f"({z} - params.{key}_near + params.{key}_total)")
    x0, x1 = (lambda ref: f"(params.{ref}_x - params.{key}_w / 2)"), (lambda ref: f"(params.{ref}_x + params.{key}_w / 2)")
    s = Sk(c, f"CutoutSlotSketch_{key}", at, p, "XZ")
    for ref in refs:
        s.rrect(ref, x0(ref), x1(ref), lo, b, f"params.{key}_corner", f"params.{key}_corner_hi")
        for sx, n in (("-", "w"), ("+", "e")):
            s.circle(f"{ref}_screw_{n}", f"params.{ref}_x {sx} params.{key}_holes / 2", z, f"params.{key}_hole_d")
    feature(body, "Pocket", f"CutoutSlots_{key}", s, depth)
    s = Sk(c, f"CutoutTabSketch_{key}", at, p, "XZ")
    for ref in refs:
        s.rrect(ref, f"params.{ref}_x - params.{key}_tab / 2", f"params.{ref}_x + params.{key}_tab / 2", f"({b} - 1 mm)", t,
                "params.cutout_small_r", "params.cutout_small_r")
    feature(body, "Pocket", f"CutoutTabs_{key}", s, depth)
    s = Sk(c, f"CutoutOpenSketch_{key}", at, p, "XZ")
    for ref in refs:
        s.rect(ref, x0(ref), x1(ref), f"({ZJ} - 1 mm)", f"({lo} + params.{key}_corner + 0.5 mm)")
    feature(body, "Pocket", f"CutoutOpen_{key}", s, depth)


def create_shell(root, p):
    """Option 2's upper piece: the lid and all four walls."""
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
    s.rrect("cavity", W, f"({X} - {W})", W, YN, "params.cavity_r", "params.cavity_r")
    feature(body, "Pocket", "Cavity", s, f"{SEAT} - {ZJ}", Reversed=True)
    s = Sk(c, "FrontBandInsideSketch", ZJ, p)
    s.rrect("inside", W, f"({X} - {W})", W, BY, "params.cavity_r", "params.inside_r")
    feature(body, "Pocket", "FrontBandInside", s, f"{HI} - {ZJ}", Reversed=True)
    hood_hollow(body, p, ZJ, f"{HIH} - {ZJ}")
    hood_corners(body, p)
    receptacles(body, p)
    open_cutouts(body, p, OUTPUTS, "at13", YF, "params.front_wall_t")
    open_cutouts(body, p, T1S, "atm13", YN, "params.north_wall_t")
    holes(body, p, "ScrewHoles", "params.front_z", shell_screws(), "params.clear_d", None, Type=THROUGH)
    s = Sk(c, "PinHolesSketch", ZJ, p)
    for n, x, y in PINS:
        s.circle(n, x, y, "params.pin_d")
    feature(body, "Pocket", "PinHoles", s, "params.pin_h", Reversed=True)
    outside_rounds(body, p, False)
    return body


BODIES = {"cover": {"Tub": create_cover_tub, "Cover": create_cover},
          "clamshell": {"Tray": create_tray, "Shell": create_shell}}.get(CASE)      # else model_liquid.py's
