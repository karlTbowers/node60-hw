"""The board's test points as thin copper bodies, for the board design in Fusion (user, 2026-12-14: "model the test
point locations on the PCB"): each test point's exposed copper (its solder-mask opening, from exposed_copper.py),
COPPER thick, on the board's face where it is, in the enclosure frame, named by its reference.

    freecadcmd mechanical/testpoints_step.py     # -> mechanical/build/joint/testpoints.step

kicad-cli's STEP has no pads and the 1 mm test pads have no 3D model, so without this they do not show at all.
fusion/board.py imports the file into node60-board beside the board's own STEP (component TestPoints).
"""
import json
from pathlib import Path

import FreeCAD as App
import Import
import Part

MECH = Path(__file__).resolve().parent if "__file__" in globals() else Path("mechanical").resolve()
P = json.loads((MECH / "build" / "params.json").read_text())["params"]
OPEN = json.loads((MECH / "build" / "joint" / "exposed_bottom.json").read_text())
OUT = MECH / "build" / "joint" / "testpoints.step"
V = App.Vector
COPPER = 0.05                          # 1 oz copper and its finish, standing proud of the board's face (mm)
BOTTOM = P["board_z0"]                 # the board's underside
_pcb = max(Part.read(str(MECH / "build" / "joint" / "board.step")).Solids, key=lambda s: s.BoundBox.XLength * s.BoundBox.YLength)
TOP = BOTTOM + _pcb.BoundBox.ZLength   # its top face, as kicad-cli draws the board body (1.93 mm for the 2.0 mm board)

doc = App.newDocument("testpoints")
objs = []
for o in OPEN:
    if not o["testpoint"]:
        continue
    z0, dz = (BOTTOM - COPPER, COPPER) if o["side"] == "B" else (TOP, COPPER)
    vs = [V(x, y, z0) for x, y in o["poly"]]
    solid = Part.Face(Part.makePolygon(vs + [vs[0]])).extrude(V(0, 0, dz))
    ob = doc.addObject("Part::Feature", f"{o['ref']}_{o['side']}")
    ob.Label = f"{o['ref']} ({'bottom' if o['side'] == 'B' else 'top'}, {o['net'] or 'no net'})"
    ob.Shape = solid
    objs.append(ob)
Import.export(objs, str(OUT))
print(f"{OUT}: {len(objs)} test points")
