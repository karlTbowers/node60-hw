"""Joint study: does the board, with every part's 3D model, clear each version's tub, north panel and lid?

    python3 mechanical/board_step.py     # the board as STEP, without the bench-only parts (J402)
    freecadcmd mechanical/joint-study/check_fit.py

Checked: everything in its place; the board on its way in (15.1 mm north of its place and three
steps of the slide south, against the tub); the north panel on its way in (13.4 mm north and two
steps, against the board). A shared volume over 0.01 mm3 is reported, by part.
"""
import json
import os
import sys
from pathlib import Path

import FreeCAD as App
import Part

HERE = Path(__file__).resolve().parent if "__file__" in globals() else Path("mechanical/joint-study").resolve()
ROOT = HERE.parent.parent
OUT = ROOT / "mechanical" / "build" / "joint"
sys.path.insert(0, str(ROOT / "scripts"))
import enclosure_geometry as geo  # noqa: E402

V = App.Vector
S = geo.spec(geo.CURRENT)
B = S["board"]
TRAVEL = S["insert"]["main_travel"]
PANEL_TRAVEL = S["parts"]["ATM13"]["shroud"] + S["insert"]["clear"]

# Part.read gives every body where the board has it (names are lost: a hit is reported by its place).
parts = [(f"body at x {s.BoundBox.Center.x:.0f} y {s.BoundBox.Center.y:.0f}", s) for s in Part.read(str(OUT / "board.step")).Solids]
pcb = max(parts, key=lambda p: p[1].BoundBox.XLength * p[1].BoundBox.YLength)
bb = pcb[1].BoundBox
print(f"{len(parts)} bodies; board body {pcb[0]}: x {bb.XMin:.2f}..{bb.XMax:.2f}, y {bb.YMin:.2f}..{bb.YMax:.2f}, z {bb.ZMin:.2f}..{bb.ZMax:.2f}")
shift = V(B["x0"] - bb.XMin, B["y0"] - bb.YMin, B["z0"] - bb.ZMin)
assert abs(bb.XLength - (B["x1"] - B["x0"])) < 0.01 and abs(bb.YLength - (B["y1"] - B["y0"])) < 0.01, "board body is not the outline"
parts = [(f"body at x {s.BoundBox.Center.x + shift.x:.1f}, y {s.BoundBox.Center.y + shift.y:.1f}, top z {s.BoundBox.ZMax + shift.z:.1f}",
          s.translated(shift)) for n, s in parts]


def hits(piece, move):
    pb, out = piece.BoundBox, {}
    for name, s in parts:
        b = s.BoundBox
        b.move(move)
        if not pb.intersect(b):
            continue
        v = piece.common(s.translated(move)).Volume
        if v > 0.01:
            out[name] = round(out.get(name, 0) + v, 2)
    return out


VERSIONS = os.environ["NODE60_ONLY"].split() if os.environ.get("NODE60_ONLY") else (
    "rim", "thick", "step", "thick-lip", "flat", "slope", "hood-panel")

# Cable plugs on the lid receptacles, each in the directions the placement allows: the plug's body and
# 80 mm of its cable (11 mm, assumed, as scripts/check_surlok_clearance.py), as the site's mockup draws them.
REC = S["parts"]["receptacle"]
PLUG_Z0 = REC["panel_z"] + REC["seal"] + REC["flange_t"] + 0.5
DIRS = {"N": (0, 1), "E": (1, 0), "W": (-1, 0), "S": (0, -1)}


def plugs():
    out, pl = [], REC["plug"]
    for c in S["cutouts"]:
        for d in c.get("plug_dirs", []):
            dx, dy = DIRS[d]
            a = V(c["x"] - dx * pl["back"], c["y"] - dy * pl["back"], PLUG_Z0)
            body = Part.makeBox(pl["width"], pl["back"] + pl["ahead"], pl["height"], V(-pl["width"] / 2, 0, 0))
            body.rotate(V(0, 0, 0), V(0, 0, 1), {"N": 0, "W": 90, "S": 180, "E": -90}[d])
            body.translate(a)
            z = PLUG_Z0 + pl["height"] - pl["width"] / 2
            cable = Part.makeCylinder(5.5, 80, V(c["x"] + dx * pl["ahead"], c["y"] + dy * pl["ahead"], z), V(dx, dy, 0))
            out.append((f'{c["ref"]} plug pointing {d}', body.fuse(cable)))
    return out


PLUGS = plugs()
result = {}
for version in VERSIONS:
    pieces = {n: Part.read(str(OUT / f"{version}-{n}.step")) for n in ("tub", "northpanel", "lid")}
    r = {}
    for n, p in pieces.items():
        r[f"{n}, all in place"] = hits(p, V(0, 0, 0))
    for f in (1.0, 0.8, 0.66, 0.5, 0.33, 0.15):
        r[f"tub, board {TRAVEL * f:.1f} mm north"] = hits(pieces["tub"], V(0, TRAVEL * f, 0))
    for f in (1.0, 0.8, 0.6, 0.5, 0.4, 0.2):
        # the panel that far north = the board that far south, seen from the panel
        r[f"north panel {PANEL_TRAVEL * f:.1f} mm north"] = hits(pieces["northpanel"], V(0, -PANEL_TRAVEL * f, 0))
    # The user's question (2026-12-09): lid and north panel as one cover. It has to come down
    # PANEL_TRAVEL north of its place (the T1S shrouds pass through closed cutouts) and slide south.
    if version in ("rim", "thick", "step", "thick-lip", "flat"):
        cover = pieces["lid"].fuse(pieces["northpanel"])
        for f in (1.0, 0.5):
            r[f"lid and north panel as one cover, {PANEL_TRAVEL * f:.1f} mm north"] = hits(cover, V(0, -PANEL_TRAVEL * f, 0))
    top = pieces["lid"].fuse(pieces["northpanel"]).fuse(pieces["tub"])
    gaps = sorted((round(top.distToShape(p)[0], 2), n) for n, p in PLUGS)
    r["nearest cable plugs (mm)"] = {n: g for g, n in gaps[:3]}
    result[version] = r
    for k, v in r.items():
        print(version, "|", k, "|", "clear" if not v else json.dumps(v))
(OUT / "fit.json").write_text(json.dumps(result, indent=1) + "\n")

# The check must find a collision when there is one: two planted ones, and where the parts are.
allb = App.BoundBox()
for n, s in parts:
    allb.add(s.BoundBox)
print("all bodies: x %.2f..%.2f, y %.2f..%.2f, z %.2f..%.2f" % (allb.XMin, allb.XMax, allb.YMin, allb.YMax, allb.ZMin, allb.ZMax))
tub, lid = (Part.read(str(OUT / f"rim-{n}.step")) for n in ("tub", "lid"))
for what, h in (("board 3 mm south against the tub", hits(tub, V(0, -3, 0))), ("board 6 mm up against the lid", hits(lid, V(0, 0, 6)))):
    print("planted:", what, "->", len(h), "bodies hit", "(%.0f mm3)" % sum(h.values()))
    assert h, "the check found nothing where a collision was planted"
