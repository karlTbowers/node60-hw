#!/usr/bin/env python3
"""Do hand-made features survive a parameter update?  python3 mechanical/tests/test_hand_edit.py

On a copy of the FreeCAD model: add a fillet and a recess the scripts don't know about (as a person
would in the GUI), then run the normal update with six parameters changed (a receptacle moved
4 mm, the hood 2 mm wider, the lid 1 mm thicker, the walls 2 mm thicker, the floor 2 mm thinner, an
output connector moved 1 mm), twice, so the file is saved and reopened between.
Passes when both hand features are still there and every feature of the three bodies is valid.
(Until the joint was modelled, 2026-12-09, it also worked the lid's volume out by hand.)
"""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

MECH = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(MECH))
from build import FREECADCMD  # noqa: E402

COPY, STEP = MECH / "build" / "hand-edit-test.FCStd", MECH / "build" / "hand-edit-test.step"
CHANGE = ["J901_x=175.85", "hood_x0=75.94", "lid_t=5", "rim=10", "floor_t=6", "J906_x=101.2"]


def run(cmd, **env):
    r = subprocess.run(cmd, env=dict(os.environ, NODE60_MECH=str(MECH), **env), capture_output=True, text=True)
    out = "\n".join(line for line in r.stdout.splitlines() if re.match(r"hand:|tub:|northpanel:|lid:|saved|PROBLEM|reference check", line))
    print(out)
    return r.stdout + r.stderr


shutil.copy(MECH / "node60-enclosure.FCStd", COPY)
out = run([FREECADCMD, str(MECH / "tests" / "add_hand_features.py")], NODE60_FCSTD=str(COPY))
assert "hand: saved" in out, out[-2000:]
ok = True
for n in (1, 2):
    print(f"--- update {n} with {CHANGE}")
    out = run([sys.executable, str(MECH / "build.py"), "--fcstd", str(COPY), "--step", str(STEP), *CHANGE])
    ok = ok and "HandFillet" in out and "HandLabel" in out and "\nsaved " in out and "PROBLEM" not in out
subprocess.run([sys.executable, str(MECH / "params.py")], check=True, capture_output=True)   # put the real parameters back
print("PASS: hand features survived" if ok else "FAILED")
sys.exit(0 if ok else 1)
