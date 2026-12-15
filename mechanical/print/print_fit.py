"""The printed board (make_print.py's board.step) against the case's pieces: in place, on the 15.1 mm slide in the
tub and with the north panel coming on (moved north as check_fit.py does). Run with freecadcmd after make_print.py."""
import sys
from pathlib import Path

import FreeCAD as App
import Part

MECH = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MECH.parent / "scripts"))
import enclosure_geometry as geo  # noqa: E402

S = geo.spec(geo.CURRENT)
TRAVEL = S["insert"]["main_travel"]
PANEL = S["parts"]["ATM13"]["shroud"] + S["insert"]["clear"]     # as check_fit.py
board = Part.read(str(MECH / "build" / "print" / "board.step"))
pieces = {n: Part.read(str(MECH / "build" / f"{n}.step")) for n in ("tub", "northpanel", "lid")}
bad = []
for n, p in pieces.items():
    v = board.common(p).Volume
    print(f"in place, {n}: {v:.3f} mm3, gap {board.distToShape(p)[0]:.2f} mm")
    bad += [n] if v > 1e-3 else []
for f in (1.0, 0.8, 0.6, 0.4, 0.2):
    v = board.translated(App.Vector(0, TRAVEL * f, 0)).common(pieces["tub"]).Volume
    print(f"slide, board {TRAVEL * f:.1f} mm north, tub: {v:.3f} mm3")
    bad += ["slide"] if v > 1e-3 else []
for f in (1.0, 0.5):
    v = pieces["northpanel"].translated(App.Vector(0, PANEL * f, 0)).common(board).Volume
    print(f"north panel {PANEL * f:.1f} mm north: {v:.3f} mm3")
    bad += ["panel"] if v > 1e-3 else []
print("print fit:", "ok" if not bad else "OVERLAPS " + ", ".join(bad))
