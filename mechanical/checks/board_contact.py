"""Does anything in the tub that touches the board's underside sit on exposed copper? (user, 2026-12-14: the posts
must not sit on a test point's exposed copper)

    python3 mechanical/params.py
    <KiCad's python3> mechanical/exposed_copper.py              # the board's openings in B.Mask
    freecadcmd mechanical/checks/board_contact.py               # after build.py: build/{tub,northpanel}.step

The faces that meet the board are the tub's and the north panel's upward flat faces at the board's underside (the
side blocks round the mounting holes and the ledge under the board's edges) and, through a thermal pad, those heat_pad_t below it (the heat pads
beside the output switches). Each opening in B.Mask is compared with them in plan: where the board sits, and over
the whole 15.1 mm slide south onto its place (the board rests on the posts and the ledge as it slides, so copper
that passes over them is rubbed). Reported: every opening within MARGIN of a face, test points first. Copper on a
net that a direct contact face presses where the board sits fails the check (user, 2026-12-14: contact on the way in
does not matter, the board is not powered then; the thermal pads do not conduct; a fiducial has no net).
"""
import json
import os
import sys
from pathlib import Path

import FreeCAD as App
import Part

MECH = Path(__file__).resolve().parent.parent if "__file__" in globals() else Path("mechanical").resolve()
ROOT = MECH.parent
sys.path.insert(0, str(ROOT / "scripts"))
import enclosure_geometry as geo  # noqa: E402

V = App.Vector
STEPS = Path(os.environ.get("NODE60_STEP_DIR", MECH / "build"))
P = json.loads((MECH / "build" / "params.json").read_text())["params"]
OPEN = [o for o in json.loads((MECH / "build" / "joint" / "exposed_bottom.json").read_text()) if o["side"] == "B"]
TRAVEL = geo.spec(geo.CURRENT)["insert"]["main_travel"]
BZ, PAD_T = P["board_z0"], P["heat_pad_t"]
MARGIN = 1.0                                  # report openings closer than this to a contact face (mm)


def hull(pts):
    """2D convex hull (monotone chain)."""
    pts = sorted(set(map(tuple, pts)))
    if len(pts) < 3:
        return pts
    cross = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])   # noqa: E731
    lo, hi = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], p) <= 0:
            hi.pop()
        hi.append(p)
    return lo[:-1] + hi[:-1]


def face(pts):
    vs = [V(x, y, 0) for x, y in pts]
    return Part.Face(Part.makePolygon(vs + [vs[0]]))


tub = Part.read(str(STEPS / "tub.step"))
panel = Part.read(str(STEPS / "northpanel.step"))          # holds the side blocks' last panel_inset (2026-12-14)
contact = {"direct": [], "thermal pad": []}
on_slide = []                                              # the tub's direct faces: the board slides in over them with
for body, f in [("tub", f) for f in tub.Faces] + [("panel", f) for f in panel.Faces]:   # the panel off; the panel goes

    if f.Surface.__class__.__name__ != "Plane" or f.normalAt(0, 0).z < 0.999:
        continue
    z = f.BoundBox.ZMax
    kind = "direct" if abs(z - BZ) < 1e-3 else "thermal pad" if abs(z - (BZ - PAD_T)) < 1e-3 else None
    if kind:                                                # on after, over no more than where it ends up
        contact[kind].append(f.translated(V(0, 0, -z)))
        if kind == "direct" and body == "tub":
            on_slide.append(contact[kind][-1])
print("faces touching the board: " + ", ".join(f"{k} {len(v)} ({sum(x.Area for x in v):.0f} mm2)" for k, v in contact.items()))

rows, fail = [], 0
for o in OPEN:
    if o["dnp"]:
        continue
    here = face(o["poly"])
    slid = face(hull([tuple(q) for q in o["poly"]] + [(x, y + TRAVEL) for x, y in o["poly"]]))     # where the opening passes on the way in
    for kind, faces in contact.items():
        for when, shape in (("in place", here), ("sliding in", slid)):
            if when == "sliding in":
                if kind == "thermal pad":
                    continue                   # the heat pads stop below the board; the thermal pad goes on after
                faces = on_slide
            d = min(shape.distToShape(f)[0] for f in faces)
            if d < MARGIN:
                rows.append((not o["testpoint"], round(d, 3), o["ref"], o["pad"], o["net"], kind, when))
                fail += d < 1e-6 and kind == "direct" and when == "in place" and bool(o["net"])
rows.sort()
for tp, d, ref, pad, net, kind, when in rows:
    print(f"{'TP ' if not tp else '   '}{ref:7s} pad {pad:3s} {net:24s} {d:6.3f} mm from a {kind} face, {when}")
tps = sum(1 for o in OPEN if o["testpoint"] and not o["dnp"])
print(f"{len(OPEN)} openings in B.Mask ({tps} test points); {len(rows)} within {MARGIN} mm of a face; "
      f"{fail} on a net and pressed where the board sits")
print("board contact: " + ("ok" if not fail else "FAIL"))
