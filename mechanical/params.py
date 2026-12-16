#!/usr/bin/env python3
"""Enclosure parameters for the CAD model, taken from the placement scripts.

scripts/enclosure_geometry.py (which reads scripts/place_connectors.py) is the source of every
number here: nothing is typed in. The result is one flat table of named lengths in millimetres,
in the enclosure frame (origin at the front-left-bottom outer corner, x east, y north, z up).

    python3 mechanical/params.py [v15] [--set name=value ...]   # writes mechanical/build/params.json

--set overrides a value for a what-if run (a moved receptacle, a thicker lid); the override is
recorded in the file under "overrides" so a build made from it can't pass for the real one.
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import enclosure_geometry as geo  # noqa: E402

OUT = Path(__file__).resolve().parent / "build" / "params.json"


# The joint between tub, lid and north panel (user, 2026-12-09: thick walls, a locating lip, the north
# wall separate, a flat bottom, floor 8 mm with M4). These are not in the placement scripts: version 15's
# inside stays, and this material is added outside it. The figures marked (C) are Claude's from the
# joint study, not reviewed one by one.
JOINT = {
    "rim": 8.0,              # walls thicker by this, outward (C): an M4 on its centre line
    "front_wall_t": 14.8,    # front wall, flush with the output connectors' ends (user, 2026-12-09: "make them
                             # flush"): the AT13's shroud ends 14.79 mm from the wall's inside face (Amphenol's STEP)
    "north_wall_t": 12.9,    # north panel, flush with the T1S connectors' latch tabs, 12.90 mm (the same)
    "floor_t": 8.0,          # floor thickness, grown downward (user: "Keep 8 mm, M4")
    "thread": 6.0,           # the lid screws' and panel screws' M4 tapped holes, drilled this deep to the shoulder (C);
                             # the drill's 118 degree point goes about 1 mm further
    "thread_len": 5.0,       # full M4 thread in every tapped hole (user, 2026-12-13: "turn those holes into the Fusion
                             # tapped hole features"; the length is Claude's: 1 mm short of the drilled depth for the tap)
    "tap_d": 3.3,            # M4 tap drill (Fusion's tapped hole is drawn 3.332, the 6H minor diameter's mid-tolerance)
    "clear_d": 4.5,          # M4 clearance hole
    # Gasket (2026-12-12, user: "Yes" to designing it; every figure here is Claude's, from Parker's O-Ring Handbook
    # ORD 5700, Design Chart 4-2, face seal glands, AS568 -0xx: 1.78 +/- 0.08 mm cord, gland depth 1.27 to 1.37 mm,
    # 19 to 32 % squeeze, groove 2.57 to 2.72 mm wide for liquids). The groove is in the tops of the tub and the
    # north panel, not in the lid: the cord lies in it under gravity while the lid goes on, and under the slopes
    # there is wall to cut it into (the lid's strip over a 60 degree slope is 2.0 mm thick across it).
    "groove_w": 2.65,        # 2.57 to 2.72 (Parker); fill 71 % nominal, 82 % at the worst tolerances
    "groove_d": 1.32,        # 1.27 to 1.37 (Parker), measured across the surface, also on the slopes: 26 % squeeze
    "groove_land": 1.0,      # metal between the groove and the cavity; outside it 1.35 mm to the lid screws' threads
    "knee_r": 7.0,           # the wall top's radius at each end of each slope (the lid's matches): the groove's
                             # bottom then bends at 5.68 and 8.32 mm, over three times the cord (Parker: a groove's
                             # inside corner radius at least three times the cross-section)
    "lid_knee_r": 7.0,       # the lid's top over each slope, rounded at its upper edge and its foot as the wall top is
                             # (user, 2026-12-12: "smooth curves just like you just made the wall slopes"; the radius is
                             # Claude's: the wall's), in the same Fusion fillet as top_round_r. The lid stays as thick
                             # across each slope as before, 2.83 mm at 45 degrees, 2.0 at 60.
    "knee_m": 6.0,           # how far the knee profiles reach past the sharp corner (> knee_r * tan(30 deg) = 4.04)
    "riser_t": 2.5,          # the upright walls of the raised band and the hood (C; 3 mm, the wall's, until 2026-12-10):
                             # at 3 mm the hood's inside was exactly as wide as the two T1S connectors (0.00 mm) and the
                             # band's riser 0.20 mm behind the output connectors; thinner leaves 0.5 mm, outside unchanged
    "lip_t": 3.0,            # locating lip under the lid, inside the walls (C); 2.0 until 2026-12-15 (user: "slightly
                             # thicker to help with machining"): 4 mm tall on 3 mm, and its inside corners take inside_r
    "lip_h": 4.0,            # 2.5 until 2026-12-15 (user: "Fillet + gap + lead-in + 4 mm"): the cord stands 0.46 to 0.59 mm
                             # proud of the wall top and lifts the lid up to 1.18 mm on the 60 degree slopes before it
                             # is squeezed, so the lip is 2.8 to 3.4 mm into the cavity when the lid first touches the
                             # cord (1.3 to 2.0 at 2.5 mm); its bottom stays 4.9 mm above the board (C)
    "lip_gap": 0.2,          # between the lip and the cavity's walls, each side (2026-12-15; line to line before) (C):
                             # less than an M4 screw's play in its 4.5 mm clearance hole, so the lip locates, not the
                             # screws; its outside corners are cavity_r - lip_gap about the cavity's corner centres; its
                             # inside corners (user, 2026-12-15: "filet the inside corners") are inside_r, the 6 mm cutter
                             # that mills the lid's underside inside the lip, so the lip is thicker across the corner
    "lip_chamfer": 0.5,      # lead-in, 45 degrees, on the lip's bottom outside edge (2026-12-15) (C)
    "rec_hole": 6.0,         # the receptacles' M4 screw holes, blind in the lid's screw pads (user, 2026-12-13: tapped in
                             # the aluminium, no way through into the cavity): drilled 3.3 this deep from the lid's top,
                             # 5 mm of full thread; pad and plate are 8 mm, so 2 mm of floor, about 1 mm under the drill's
                             # point (Claude's figures)
    "outer_chamfer": 0.5,    # 45 degree chamfer on every sharp outside edge of the closed case (user, 2026-12-12: "the
                             # notes plus 0.5 mm chamfers in the model", for machining and the anodize); 0.5 is the most
                             # the north panel takes: its side screws' heads come within 0.5 mm of the side faces
    "cutout_small_r": 1.5,   # the connector cutouts' small inside corners (C): Amphenol's drawings give R0.76 and
                             # R0.80 for a thin panel; through 13 to 15 mm of wall that needs a cutter no one has
    "panel_inset": 6.0,      # the tub-panel joint, this far south of the cavity's north face (user, 2026-12-14: "Whole
                             # plane south"): the tub's floor and walls end in one flat face at y 108 and the panel takes
                             # a 6 mm strip (floor and wall stubs) with the cavity's two north corners machined in it, so
                             # no curve or feather edge meets the joint; 1.5 mm of straight wall and groove past the
                             # corners' tangent points (C). Until then the joint was at the cavity's face and the panel's
                             # corner fills sat on the tub's floor and against its walls, thinning to nothing.
    "cavity_r": 4.5,         # the tub's two front cavity corners (C): 37.7 mm deep, JLCCNC's depth / 10 + 0.5 asks
                             # R4.3; the board's corners are R5 for it (placement/2026-12-10-board-corners)
    "inside_r": 3.0,         # inside corners elsewhere (C): a 6 mm cutter. So far: the hood's two inside corners
    "top_round_r": 4.0,      # the lid's outside where the raised band and hood meet the slopes and the low lid (user,
                             # 2026-12-12: "make these areas look better and smoother"): one Fusion fillet over the band's
                             # and the hood's top edges, the hood's outer corners, where each block's cone meets the band
                             # or the hood, and the feet of the band and the hood. The 2 mm chamfers on the band's and the
                             # hood's top edges (user, 2026-12-09) are gone with it. 4 mm is the largest Fusion makes
                             # there (5 fails where the rounds meet); Claude's figure.
    # Lid screws, 22 since 2026-12-12 (user: "Yes, apply it"; was 19): spaced 18 to 42 mm along the gasket (10 to
    # 67 before), one either side of each slope, one at each north corner, and the hood's clear of the T1S cutouts
    # (its two at x 94.85 and 142.85 had threads ending 0.015 mm above them). Positions are Claude's.
    "lid_screw_y1": 20.0,    # along the side walls (C): one under the band, before the slope (12 until 2026-12-12)
    "lid_screw_y2": 54.0,    # past the slope: 40 until the slopes, it would stand on one; 52 until the knees were
                             # rounded (2026-12-12): the lid's clearance hole reached the round, which ends at y 51.45
    "lid_screw_y3": 84.0,    # (75, and a fourth at 107, until 2026-12-12: the north corner screw took its place)
    "lid_screw_north_x1": 27.0,  # on the north panel, from each side; a screw at each north corner as well
    "lid_screw_north_x2": 58.0,  # just before the hood's slope (one at 40 until 2026-12-12)
    "lid_screw_hood_dx": 32.35,  # under the hood: one in its middle and one this far either side (24, none in the
                                 # middle, until 2026-12-12); the nearest keeps 3.85 mm of metal to a T1S cutout
    "panel_screw_z1": 4.0,       # panel screws into each side-wall end (C)
    "panel_screw_z2": 10.0,      # 14 until 2026-12-12: below the north corner's lid screw thread (1.95 mm of metal)
    "panel_screw_x1": 20.0,      # panel screws into the floor's edge, from each side, plus one in the middle (C)
    "panel_screw_x2": 70.0,
}


# Under the board (user, 2026-12-13: "Okay try it all", after the rough study of standoffs, a ring round the board,
# pillars under the output switches and heat pads beside them). The board slides 15.1 mm south onto its place
# with the north panel off, so anything rising from the floor must clear every bottom-side part that passes over
# it on the way; the figures below are Claude's from that study's clearance map of the board's STEP (bottom-side
# parts as bounding boxes, through-hole parts cut at the board).
UNDER = {
    "ledge_w": 2.0,          # the ring (side rails, front ledge, the north panel's ledge) reaches this far under the
                             # board's edge: nothing hangs under the board within 3 mm of any edge (C). The tub's rails
                             # end at the joint; the panel carries the rest, on its own floor, round the board's
                             # north corners (since 2026-12-14)
    # The two side blocks (user, 2026-12-14: "2 larger solid structures" in place of the four posts, for less to
    # machine, more joint face between tub and north panel, and less air inside): solid from the floor to the
    # board's underside along each side wall, to the north panel's inside face, the panel holding the last
    # panel_inset of each; all four mounting holes in them. The outline is the user's (2026-12-14, a sketch: about
    # 23 mm wide), reached by leaving the output headers' #4-20 board screws out (user, 2026-12-14: "Leave them
    # out") and moving C606 and C805 out of the strips the blocks sweep. Since 2026-12-15 (user, on a picture:
    # "simplify this shape a little bit and smooth out the corners") each block's south end is one S-curve, no
    # corners: from the block's inner face at block_top, a convex arc and then a concave arc of block_fillet,
    # tangent to each other, into the ledge's inside face at block_foot (the convex radius follows, 24.5 mm). The
    # numbers are Claude's, near the user's sketch (which ran from about y 45.6 to 23.4): with them the M3 thread
    # at MH902/MH904 keeps 3.2 mm of metal to the curve (4.69 from the hole's centre) and the pin tail of J904
    # pin 1 / J909 pin 2 passes the curve by 1.07 mm on the slide, so the blocks need no slot for it.
    "block_w": 23.0,         # from the side wall's inside face (user's sketch); J904 pin 2 and J909 pin 1 pass 1.5 mm
                             # beside the blocks as the board slides in
    "block_top": 49.0,       # where the S-curve leaves the block's inner face (C)
    "block_foot": 21.0,      # where it meets the ledge's inside face (C)
    "block_fillet": 5.0,     # the concave arc into the ledge (C); a cutter up to 10 mm
    "block_r": 1.5,          # inside corners of the blocks, upright, where each meets the north ledge (C)
    "m3_depth": 8.0,         # M3 x 0.5 tapped hole in each post for the board's screw, drilled this deep (C)
    "m3_thread": 6.0,
    "pillar_w": 4.0,         # pillar A under each output switch's package (4.4 x 5.0 body), x by y (C)
    "pillar_l": 4.6,
    "pillar_top": 7.0,       # C607/C707/C807 (underside z 7.29) pass over the pillar as the board slides in: 0.29 below
                             # them; the package's underside is at z 7.89, so the thermal pad is 0.89 mm when seated (C)
    "heat_pad_t": 0.5,       # B: the floor pads beside each switch stop this far under the board, for a thermal pad
                             # compressed to 0.5 mm (C)
    # B's pads, from each switch's centre (x) and up from the front ledge (y): the largest rectangles with 1 mm to
    # every part, seated and on the slide (C)
    # Since 2026-12-14 (user: the output connectors' pins go through the board, "we should not be pressing on them")
    # each pad keeps 1.0 mm from the connectors' through-hole pads in place: hpw_y1 16.5 -> 15.85 (J904/J906/J908 pads
    # start at y 16.85), hpe_x1 17.05 -> 15.95 (J905/J907/J909 pin 1 pads start 16.0 to 17.05 east of the switch)
    "hpw_x0": -17.0, "hpw_x1": -1.75, "hpw_y1": 15.85,
    "hpe_x0": 2.05, "hpe_x1": 15.95, "hpe_y1": 22.25,
}
SUPPORTED = ("MH901", "MH902", "MH903", "MH904", "U601", "U701", "U801")      # footprints whose places the tub's features follow


def geo_corner_r():
    from place_connectors import CORNER_R                  # the board outline's corner radius
    return CORNER_R


def board_places(s):
    """The places of SUPPORTED on the board, in the enclosure frame: read from node60.kicad_pcb. KiCad's y runs
    south; the Edge.Cuts outline's north-west corner is the board's (x0, y1) in the enclosure frame."""
    text = (ROOT / "node60.kicad_pcb").read_text()
    edge = [b for b in text.split("\n\t(gr_rect")[1:] if '(layer "Edge.Cuts")' in b.split("\n\t)", 1)[0]]
    assert len(edge) == 1, "the outline is no longer one rectangle"
    kx, ky = (float(v) for v in edge[0].split("(start ", 1)[1].split(")", 1)[0].split())
    b, out = s["board"], {}
    for block in text.split("\n\t(footprint ")[1:]:
        if '(property "Reference" "' not in block:
            continue
        ref = block.split('(property "Reference" "', 1)[1].split('"', 1)[0]
        if ref in SUPPORTED:
            x, y = (float(v) for v in block.split("\n\t\t(at ", 1)[1].split(")", 1)[0].split()[:2])
            out[ref] = (x - kx + b["x0"], b["y1"] - (y - ky))
    assert set(out) == set(SUPPORTED), f"not on the board: {set(SUPPORTED) - set(out)}"
    return out


# Sloped shoulders (user, 2026-12-09: "Sloped shoulders"): where the lid's seat steps from the low level up to
# the band's and the hood's, wall and lid slope, so the gasket runs through and the lid screws squeeze it.
# Degrees from the horizontal, Claude's figures from the seal study: 45 on the side walls, 50 beside the hood (60 since 2026-12-11).
SLOPE_SIDE_DEG, SLOPE_HOOD_DEG = 45.0, 60.0     # user, 2026-12-09: 60 on all four tried for machining and dropped ("let's not use the 60 degree slopes");
                                                # user, 2026-12-11: 60 beside the hood (was 50), shortening each 17.16 -> 11.81 mm

# The lid's block over each slope ends in a quarter cone (user, 2026-12-12: "Option 2 is plan of record"); until
# then it was hipped, its other side sloping away at HIP_DEG. The cone reaches as far from the slope as that hip did
# (hip_run): at 45 degrees the blocks at the band's ends would reach a battery plug that points outward (C).
HIP_DEG = 60.0


def params(version):
    s = geo.spec(version)
    raised = {r["label"]: r for r in s["raised"]}
    front, hood = raised["raised front"], raised["T1S hood"]
    surlok = s["cutout_types"]["SURLOK"]
    p = {
        "outside_x": s["outside"]["x"],
        "outside_y": s["outside"]["y"],
        "low_z": s["outside"]["z"],            # outer face of the low lid
        "wall": s["wall"],
        "lid_t": s["lid_thickness"],
        "front_y1": front["y1"],               # raised front band: full width, y 0 to front_y1
        "front_z": front["z"],
        "hood_x0": hood["x0"],                 # T1S hood: x hood_x0 to hood_x1, y hood_y0 to the back
        "hood_x1": hood["x1"],
        "hood_y0": hood["y0"],
        "hood_z": hood["z"],
        "rec_d": surlok["d"],                  # receptacle hole
        "rec_square": surlok["screw_square"],  # its four M4 screws, on a square of this side
        "boss_d": geo.BOSS_D,
        "boss_h": geo.BOSS_H,
    }
    assert front["x0"] == 0 and front["y0"] == 0 and front["x1"] == p["outside_x"], "front band no longer spans the width"
    assert hood["y1"] == p["outside_y"], "hood no longer reaches the back wall"
    p.update(JOINT)
    b = s["board"]
    p.update({"board_x0": b["x0"], "board_x1": b["x1"], "board_y0": b["y0"], "board_y1": b["y1"], "board_z0": b["z0"],
              "board_r": geo_corner_r()})
    p.update(UNDER)
    for ref, (x, y) in board_places(s).items():
        p[f"{ref.lower()}_x"], p[f"{ref.lower()}_y"] = x, y
    rise = front["z"] - s["outside"]["z"]                # low seat to the band's seat
    assert abs(hood["z"] - front["z"]) < 1e-9, "band and hood are no longer the same height: the hood's slope needs its own rise"
    p["slope_side_run"] = rise / math.tan(math.radians(SLOPE_SIDE_DEG))    # the slope's length in plan
    p["slope_hood_run"] = rise / math.tan(math.radians(SLOPE_HOOD_DEG))
    p["hip_run"] = rise / math.tan(math.radians(HIP_DEG))
    for key, deg in (("side", SLOPE_SIDE_DEG), ("hood", SLOPE_HOOD_DEG)):
        half = math.tan(math.radians(deg) / 2)
        p[f"knee_t_{key}"] = JOINT["knee_r"] * half       # a knee round's centre from the sharp corner, along the flat
        p[f"groove_k_{key}"] = JOINT["groove_d"] * half   # the groove bottom's sharp corner, back from the wall's
    for key, typ in (("at13", "AT13"), ("atm13", "ATM13")):          # wall connectors: panel cutout and seal area
        t = s["cutout_types"][typ]
        p.update({f"{key}_w": t["width"], f"{key}_full": t["full"], f"{key}_total": t["total"], f"{key}_tab": t["tab"],
                  f"{key}_near": t["near"], f"{key}_holes": t["holes"], f"{key}_hole_d": t["hole_d"], f"{key}_corner": t["corner"],
                  # the slot's corners away from the board: the drawing's large radius on the AT13 (4 x R4.32), a
                  # small one on the ATM13 (2 x R4.00 by the board, 6 x R0.80 elsewhere)
                  f"{key}_corner_hi": t["corner"] if typ == "AT13" else JOINT["cutout_small_r"],
                  f"{key}_seal_w": t["seal"][0], f"{key}_seal_h": t["seal"][1]})
    for c in s["cutouts"]:
        if c["face"] in ("front", "back"):
            key = c["type"].lower()
            assert c["near_edge"] == "down" and p.setdefault(f"{key}_z", c["z"]) == c["z"], c
            assert (c["face"] == "front") == (key == "at13"), c
            p[f'{c["ref"]}_x'] = c["x"]
    for c in s["cutouts"]:
        if c["face"] == "top":
            assert c["type"] == "SURLOK", c
            p[f'{c["ref"]}_x'], p[f'{c["ref"]}_y'] = c["x"], c["y"]
    # The spec lists each boss on its own; the model derives them from the receptacle centres and the
    # screw square. Check the two agree here (checks/check_lid.py also builds a lid from the spec's list).
    h, seen = p["rec_square"] / 2, set()
    for b in s["bosses"]:
        cx, cy = p[f'{b["for"]}_x'], p[f'{b["for"]}_y']
        assert abs(abs(b["x"] - cx) - h) < 1e-9 and abs(abs(b["y"] - cy) - h) < 1e-9 and b["d"] == p["boss_d"], b
        assert abs(b["z1"] - (p["low_z"] - p["lid_t"])) < 1e-9 and abs(b["z1"] - b["z0"] - p["boss_h"]) < 1e-9, b
        seen.add((b["for"], b["x"] > cx, b["y"] > cy))
    assert len(seen) == len(s["bosses"]) == 4 * sum(c["face"] == "top" for c in s["cutouts"]), "not four bosses per receptacle"
    return {k: round(v, 6) for k, v in p.items()}


def main(argv):
    version = next((a for a in argv if a.startswith("v")), geo.CURRENT)
    p, over = params(version), {}
    for a in argv:
        if "=" in a:
            k, v = a.split("=")
            assert k in p, f"no parameter {k}"
            over[k] = [p[k], float(v)]
            p[k] = float(v)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps({"version": version, "overrides": over, "params": p}, indent=1) + "\n")
    print(f"{OUT.relative_to(ROOT)}: {version}, {len(p)} parameters" + (f", OVERRIDES {over}" if over else ""))


if __name__ == "__main__":
    main([a for a in sys.argv[1:] if a != "--set"])
