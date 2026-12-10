#!/usr/bin/env python3
"""Change each parameter by 1 mm, one at a time, in both tools, on copies.  python3 mechanical/trial-solidcraft/sweep.py

For each: FreeCAD updates a copy of the model, SolidCraft rebuilds its saved design, and
checks/check_lid.py compares both STEP files with the reference lid built from the changed
parameters and with each other. Needs build/lid.sc (see the README) and the SolidCraft CLI.
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

MECH = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(MECH))
from build import KLT_PYTHON  # noqa: E402

CLI = os.environ.get("SOLIDCRAFT_CLI", str(Path.home() / "Dev/solidcraft-trial/cli/solidcraft-cli-0.59.0-macos-aarch64/solidcraft-cli"))
B = MECH / "build"
subprocess.run([sys.executable, MECH / "params.py"], check=True, capture_output=True)
base = json.loads((B / "params.json").read_text())["params"]
failed = []
for name, value in base.items():
    new = round(value + 1.0, 6)
    shutil.copy(MECH / "node60-enclosure.FCStd", B / "sweep.FCStd")
    fc = subprocess.run([sys.executable, MECH / "build.py", "--fcstd", B / "sweep.FCStd", "--step", B / "sweep-freecad.step", f"{name}={new}"],
                        capture_output=True, text=True)
    sc = subprocess.run([CLI, "run", "--in", B / "lid.sc", "--param", f"{name}={new} mm", "--out", B / "sweep-solidcraft.step"],
                        capture_output=True, text=True)
    both = subprocess.run([KLT_PYTHON, MECH / "checks" / "check_lid.py", B / "sweep-freecad.step", B / "sweep-solidcraft.step"],
                          capture_output=True, text=True) if sc.returncode == 0 and "PASS" in fc.stdout else None
    ok = both is not None and both.returncode == 0
    why = "" if ok else ("FreeCAD: " + (fc.stdout + fc.stderr).strip().splitlines()[-1] if "PASS" not in fc.stdout
                         else "SolidCraft: " + (sc.stderr or sc.stdout).strip().splitlines()[-1] if sc.returncode
                         else " | ".join(line.strip() for line in both.stdout.splitlines() if "FAIL" in line))
    print(f"{name:12s} {value:9.3f} -> {new:9.3f}  {'ok' if ok else 'FAILED  ' + why[:300]}", flush=True)
    if not ok:
        failed.append(name)
subprocess.run([sys.executable, MECH / "params.py"], check=True, capture_output=True)   # put the real parameters back
print(f"{len(base) - len(failed)} of {len(base)} parameters: both tools rebuilt and matched the reference" + (f"; failed: {failed}" if failed else ""))
sys.exit(1 if failed else 0)
