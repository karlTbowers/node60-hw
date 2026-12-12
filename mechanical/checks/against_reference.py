"""Each exported body against the same piece built another way, from boxes, cylinders and prisms.

Run with freecadcmd (FreeCAD is used here only as a geometry kernel to read STEP; the model is Fusion's):

    NODE60_STEP_DIR=mechanical/build freecadcmd mechanical/checks/against_reference.py

Reads {tub,northpanel,lid}.step from NODE60_STEP_DIR and compares each with joint-study/seal.py's slope()
solids, built from the placement scripts directly. No volume may be unshared (0.01 mm3 allowed for round-off; the booleans are fuzzy, to 1e-5 mm first).
Prints one line per body and, for a body that differs, where: the bounding box of each piece of difference.
The last line is "reference: ok" or "reference: DIFFERS".
"""
import os
import sys
from pathlib import Path

import Part

MECH = Path(__file__).resolve().parent.parent
STEPS = Path(os.environ.get("NODE60_STEP_DIR", MECH / "build"))
os.environ["NODE60_JOINT_LIB"] = os.environ["NODE60_SEAL_LIB"] = "1"
sys.path.insert(0, str(MECH / "joint-study"))
import seal  # noqa: E402

ref = seal.slope()[0]
FUZZ = (1e-5, 1e-4, 1e-3)       # mm
bad = []
for name, r in ref.items():
    sh = Part.read(str(STEPS / f"{name.lower()}.step"))
    # A fuzzy boolean: Fusion's and the reference's faces coincide to about 1e-7 mm, and an exact boolean on
    # nearly coincident faces can fail and hand back its input unchanged. A failed cut is caught below.
    for fuzz in FUZZ:
        extra, missing = sh.cut(r, fuzz), r.cut(sh, fuzz)
        if extra.Volume < 0.5 * sh.Volume and missing.Volume < 0.5 * r.Volume:
            break
    else:
        print(f"{name.lower()}: PROBLEM the boolean against the reference failed at every tolerance tried {FUZZ}")
        bad.append(name)
        continue
    print(f"{name.lower()}: against the reference solid: {extra.Volume:.6f} mm3 extra, {missing.Volume:.6f} mm3 missing")
    if extra.Volume + missing.Volume > 0.01:
        bad.append(name)
        for what, d in (("extra", extra), ("missing", missing)):
            for s in d.Solids:
                if s.Volume > 1e-3:
                    b = s.BoundBox
                    print(f"  {what} {s.Volume:.3f} mm3 at x {b.XMin:.2f} to {b.XMax:.2f}, y {b.YMin:.2f} to {b.YMax:.2f}, "
                          f"z {b.ZMin:.2f} to {b.ZMax:.2f}")
print("reference: DIFFERS " + ", ".join(bad) if bad else "reference: ok")
