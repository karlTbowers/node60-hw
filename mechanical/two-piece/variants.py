"""The two-piece cases' parameters (user, 2026-12-16: "I want you to build both versions"): mechanical/params.py's
values for the three-piece case, with what each two-piece case changes or adds. Every figure here is Claude's.

    cover      1: tub (floor, front and side walls) + cover (lid and north wall in one piece), slid on from the north
    clamshell  2: tray (floor and a rim) + shell (lid and all four walls in one piece), split flat under the outputs
    wedge      3, no O-ring: tub and cover as 1, but the tub's top is one plane falling north that the cover closes on
    sealed     4, no O-ring: tray and shell as 2, a ring of silicone round each connector from outside
    wedge_oring  5: tub and cover as 3 with the O-ring back: the wedge's top in two slopes, so the cord has room to turn
               down the north end

Used by build.py (the Fusion designs), reference.py, liquid.py and wedge_oring.py (the check solids), check.py and check_liquid.py.
"""
import sys
from pathlib import Path

MECH = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(MECH), str(MECH.parent / "scripts")]

COVER = {
    "hood_ext": 4.0,        # the hood reaches this much further south, so its south wall passes behind the T1S connectors
                            # as the cover slides on (2.8 mm is the least; the rest is room)
    "ride": 0.8,            # the cover slides on held this high, clear of the cord (0.46 to 0.59 mm proud), then the lid
                            # screws pull it down
    "t1s_drop": 0.5,        # the T1S cutouts this much deeper at the bottom: the shrouds need `ride` of room there
    "end_rib_z": 5.5,       # the tub's north end has a rib across the floor to this height (the floor is at 3), so the
    "end_rib_t": 2.3,       # end groove fits above the floor screws; its thickness (y): 1 mm behind the groove, and the
                            # relay K501 still passes it as the board comes in
    "end_r": 5.5,           # the end groove's inside corner radius, three times the cord (Parker)
    "floor_screw_z": -1.15, # the floor's screws: 1 mm of metal between their thread and the groove, 1.85 under them
    "end_screw_z1": 4.0,    # the screws into each side wall's end
    "end_screw_z2": 10.0,
    "lid_screw_y4": 103.0,  # a fourth lid screw on each side wall, before the knee at its north end
    "lip_stop": 10.0,       # the locating lips end this far from the north wall, clear of the seat's round there
    "relief_x": 1.0,        # the hood's inside corners at the north wall: the side walls cut back this far beside the T1S
    "relief_y": 10.0,       # flanges (0.5 mm of room there), over this length, so a corner radius a cutter can make
    "relief_r": 2.5,        # stays out of the flange seals
}
CLAMSHELL = {
    "pin_d": 4.0,           # two locating pins, one in each side wall, between the second and third screws
    "pin_h": 8.0,           # how deep in each piece
    "pin_y": 69.0,
    "north_x1": 37.0,       # screws through the shell's north wall: from each side, clear of the T1S flange screws,
    "north_x2": 70.0,       # which the hood's outer two would cross; one more in the hood's middle
    "relief_x": 1.0, "relief_y": 10.0, "relief_r": 2.5,          # as the cover's
}
# The joint for a liquid gasket: faces metal to metal, the inside edge chamfered 2 mm wide at 30 degrees, 3 mm of face
# between that and each screw's clearance hole (Loctite, Liquid Gasketing Design Guide, 6.1).
SEAL = {"seal_w": 2.0, "seal_d": 1.1547, "screw_in": 4.25}
WEDGE = dict(
    SEAL,
    hood_ext=4.0, relief_x=1.0, relief_y=10.0, relief_r=2.5,     # as the cover's
    wedge_z=39.3,           # the plane's height at the front wall's inside face: the cover's front edge passes over the
                            # output headers (39.03)
    wedge_t=0.249328,       # its fall per mm, tan 14 degrees
    front_ease=1.3,         # the cover's inside front edge broken by this, so it passes the headers by 0.6 mm (at most
                            # 1.35: the band's hollow starts there)
    step_t=3.0,             # the front wall stands up to the cover's top along its outer edge, this thick: a step behind
    step_gap=0.3,           # which the cover's thin front edge ends; the gap fills with sealant
    rail_t=2.5,             # the cover over the side walls, straight up from the plane, where nothing else says
    rail_y0=39.5, rail_y1=48.5,     # level here, for a screw's head
    rail_y2=62.0,           # and down to rail_t again before the J911 and J902 plugs that point outward
    rail_gap=0.2,           # between the rails' inner parts, which reach down inside the side walls, and the walls
    rail_lead=1.0,          # those parts' lead-in chamfer
    wscrew_y1=20.0, wscrew_y2=44.0, wscrew_y3=78.0, wscrew_y4=102.0,         # lid screws on the side walls
    tap_up=0.6,             # the holes are drilled from this far over the plane at the hole's middle (it falls across it)
    wrib_z=6.0, wrib_t=2.3,         # the floor's north rib, as the cover's
    wend_z1=-0.5, wend_z2=6.4, wfloor_z=-1.25,     # screws through the north wall
    end_ease=2.0,           # the tub's top edge at the north end broken by this: the cover's inside corner there
    end_fillet=1.5,         # has this radius
)
SEALED = dict(
    SEAL,
    pin_d=4.0, pin_h=8.0, pin_y=69.0, north_x1=37.0, north_x2=70.0, relief_x=1.0, relief_y=10.0, relief_r=2.5,   # as the shell's
    seal_back=0.8,          # over the board the front and north walls stand back this far: the flange seals, 1 mm proud,
                            # keep 0.2 mm of squeeze and do not rub on the way down
    front_screw=5.0,        # the front screws' line outside the cavity, 3 mm from the chamfer there
    north_screw=8.0,        # the north ones', from the cavity's north face at the floor
    moat_d=3.0,             # the recess round each output connector and its flange screws, filled from outside
    moat_d_t1s=6.6,         # deeper at the T1S pair: their shroud is a closed tube only from 3.55 mm behind the face, so the
                            # silicone fills the recess's last 3 mm and stops 3.6 mm short of the face, or it would run
                            # into the plug's opening
    moat_m=3.2,             # past the flange screws' centres: room for a #6 socket head (5.7 mm), not a pan head
    moat_lo=3.0, moat_hi=3.0, moat_r=3.0,         # under the joint, over the cutout, corners
    thread=8.0, thread_len=7.0,     # 28.7 mm of shell takes an M4 x 35
)
WEDGE_ORING = dict(
    {k: v for k, v in WEDGE.items() if not k.startswith(("seal_", "end_", "wrib", "wend", "wfloor", "screw_in", "rail_y2"))},
    front_ease=0.9,         # less than 3's: the cover's flat has to reach past the groove's inner edge
    wscrew_y2=47.0, rail_y0=42.5, rail_y1=51.5, wscrew_y3=84.0,
    bend_y=62.0,            # south of here the plane of 3, 14 degrees; north of it a gentler one (tan 9.3 degrees) that ends
    end_z=16.1,             # at this height on the north face: the cord then has room for the edge's round (knee_r) and the
                            # corner at the floor (end_r), one after the other
    bend_r=60.0,            # the round between the two slopes
    end_rib_z=5.5, end_rib_t=2.3, end_r=5.5, floor_screw_z=-1.15,       # as 1's
    end_screw_z1=1.5, end_screw_z2=7.5,         # lower than 1's: clear of the north edge's round, which ends at z 10.2
)
EXTRA = {"wedge_oring": WEDGE_ORING, "cover": COVER, "clamshell": CLAMSHELL, "wedge": WEDGE, "sealed": SEALED}
DOCUMENT = {"cover": "node60-two-piece-cover", "clamshell": "node60-two-piece-clamshell",
            "wedge": "node60-two-piece-wedge", "sealed": "node60-two-piece-sealed-clamshell",
            "wedge_oring": "node60-two-piece-wedge-oring"}
BODIES = {"cover": ("Tub", "Cover"), "clamshell": ("Tray", "Shell"), "wedge": ("Tub", "Cover"), "sealed": ("Tray", "Shell"),
          "wedge_oring": ("Tub", "Cover")}


def slopes(p):
    """What follows from the wedge's two slopes: the second's fall per mm, the rounds' centres, and the corners of the
    groove's bottom, groove_d under the top square to it. Sketches take them as parameters (a sketch holds no such sums)."""
    from math import cos, sin, tan, atan
    w, yn, t1, yb, rb, rk, d = p["wall"], p["outside_y"] - p["wall"], p["wedge_t"], p["bend_y"], p["bend_r"], p["knee_r"], p["groove_d"]
    zb = p["wedge_z"] - (yb - w) * t1
    t2 = (zb - p["end_z"]) / (yn - yb)
    a1, a2 = atan(t1), atan(t2)
    cut = rb * tan((a1 - a2) / 2)                               # from the bend's corner to where its round starts
    n1, n2 = (1 + t1 * t1) ** 0.5, (1 + t2 * t2) ** 0.5
    yk = yn - rk
    g1, g2 = (lambda y: zb - (y - yb) * t1 - d * n1), (lambda y: zb - (y - yb) * t2 - d * n2)      # the groove's bottom
    yg = yb - d * (n1 - n2) / (t1 - t2)                          # where its two slopes meet
    return {"bend_z": zb, "wedge_t2": t2, "wedge_n2": n2,
            "bend_cy": yb - cut * cos(a1) + rb * sin(a1), "bend_cz": zb + cut * sin(a1) + rb * cos(a1),
            "knee_cz": zb - (yk - yb) * t2 - rk * n2,
            "gbend_y": yg, "gbend_z": g1(yg), "gfront_z": g1(w + p["cavity_r"]), "gend_z": g2(yn - d)}


def params(variant):
    import enclosure_geometry as geo
    import params as base
    p = base.params(geo.CURRENT)
    p.update(EXTRA[variant])
    if variant in ("cover", "wedge", "wedge_oring"):
        p["hood_y0"] = round(p["hood_y0"] - p["hood_ext"], 6)
    else:
        p["joint_z"] = round(p["at13_z"] - p["at13_near"], 6)        # the output cutouts' bottoms
    if variant == "wedge_oring":
        p.update({k: round(v, 6) for k, v in slopes(p).items()})
    if variant in ("wedge", "wedge_oring"):
        p["wedge_n"] = round((1 + p["wedge_t"] ** 2) ** 0.5, 6)      # the plane's length per mm of y
    if variant == "sealed":
        p["back_z"] = round(p["board_z0"] + 1.93, 6)                 # the board's top, where the flange seals start
    return p
