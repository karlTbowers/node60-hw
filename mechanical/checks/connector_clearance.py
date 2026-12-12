"""How close is the case to the wall connectors?   freecadcmd mechanical/checks/connector_clearance.py

Each of the eight wall connectors (Amphenol's models, from build/joint/board.step) against the lid,
the tub and the north panel as exported by build.py: the nearest distance to each piece, and the room
on each side of the connector's body inside the raised band or hood. Read-only.
"""
import os
import sys
from pathlib import Path

import FreeCAD as App
import Part

HERE = Path(__file__).resolve().parent if "__file__" in globals() else Path("mechanical/checks").resolve()
ROOT = HERE.parent.parent
BUILD = ROOT / "mechanical" / "build"
sys.path.insert(0, str(ROOT / "scripts"))
import enclosure_geometry as geo  # noqa: E402

V = App.Vector
S = geo.spec(geo.CURRENT)
B, W = S["board"], S["wall"]
raised = {r["label"]: r for r in S["raised"]}
band, hood = raised["raised front"], raised["T1S hood"]
LT = S["lid_thickness"]
sys.path.insert(0, str(ROOT / "mechanical"))
import params as params_py  # noqa: E402
RISER = params_py.JOINT["riser_t"]             # the band's and the hood's upright walls
board = Part.read(str(BUILD / "joint" / "board.step"))
pcb = max(board.Solids, key=lambda s: s.BoundBox.XLength * s.BoundBox.YLength).BoundBox
shift = V(B["x0"] - pcb.XMin, B["y0"] - pcb.YMin, B["z0"] - pcb.ZMin)
STEPS = Path(os.environ.get("NODE60_STEP_DIR", BUILD))          # the exported bodies (build.py --step-dir for a what-if)
pieces = {n: Part.read(str(STEPS / f"{n}.step")) for n in ("lid", "tub", "northpanel")}
inside = {"x0": W, "x1": S["outside"]["x"] - W}
print("room round each connector's body, mm (inside faces of the raised band or hood; negative = overlap)")
for c in S["cutouts"]:
    if c["face"] not in ("front", "back"):
        continue
    out = -1 if c["face"] == "front" else 1
    s = next(q.translated(shift) for q in board.Solids if abs(q.BoundBox.Center.x + shift.x - c["x"]) < 2 and q.BoundBox.ZLength > 20
             and (q.BoundBox.YMin + shift.y < 0 if out < 0 else q.BoundBox.YMax + shift.y > S["outside"]["y"]))
    # the body inside the case: the part of the model behind the wall's inside face
    yin = W if out < 0 else S["outside"]["y"] - W
    body = s.common(Part.makeBox(80, 60, 60, V(c["x"] - 40, yin if out < 0 else yin - 60, 0))).BoundBox
    r = band if out < 0 else hood
    above = r["z"] - LT - body.ZMax
    if out < 0:
        behind = (r["y1"] - RISER) - body.YMax
        west, east = body.XMin - inside["x0"], inside["x1"] - body.XMax
    else:
        behind = body.YMin - (r["y0"] + RISER)
        west, east = body.XMin - (r["x0"] + RISER), (r["x1"] - RISER) - body.XMax
    near = {n: p.distToShape(s)[0] for n, p in pieces.items()}
    print(f'{c["ref"]} {c["label"]:15s} above {above:5.2f}  behind {behind:5.2f}  west {west:6.2f}  east {east:6.2f}   '
          f'nearest: lid {near["lid"]:.2f}, tub {near["tub"]:.2f}, north panel {near["northpanel"]:.2f}')
outs = sorted(c["x"] for c in S["cutouts"] if c["face"] == "front")
print(f"output connectors: pitch {outs[1] - outs[0]:.1f} mm; T1S pair: pitch {abs(S['cutouts'][6]['x'] - S['cutouts'][7]['x']):.1f} mm")
