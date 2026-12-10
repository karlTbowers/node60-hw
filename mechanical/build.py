#!/usr/bin/env python3
"""Bring the enclosure model up to date with the placement scripts and export it.

    python3 mechanical/build.py                 # parameters -> FreeCAD file -> check -> STEP
    python3 mechanical/build.py --create        # first time only: make the FreeCAD file
    python3 mechanical/build.py --fcstd F --step S [name=value ...]   # a what-if on a copy

The FreeCAD file is edited by hand and by script; this only ever writes its `params` sheet.
"""
import os
import subprocess
import sys
from pathlib import Path

MECH = Path(__file__).resolve().parent
FREECADCMD = "/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd"


def main(argv):
    env = dict(os.environ, NODE60_MECH=str(MECH), NODE60_DO="create" if "--create" in argv else "update")
    for flag, var in (("--fcstd", "NODE60_FCSTD"), ("--step", "NODE60_STEP")):
        if flag in argv:
            env[var] = str(Path(argv[argv.index(flag) + 1]).resolve())
    sets = [a for a in argv if "=" in a]
    subprocess.run([sys.executable, MECH / "params.py", *sets], check=True)
    r = subprocess.run([FREECADCMD, str(MECH / "freecad" / "model.py")], env=env, capture_output=True, text=True)
    keep = ("tub:", "northpanel:", "lid:", "saved", "changed", "new parameter", "PROBLEM", "parameters unchanged", "reference check")   # FreeCAD's own chatter is dropped
    print("\n".join(line for line in r.stdout.splitlines() if line.startswith(keep)), flush=True)
    # freecadcmd exits 0 even when the script raised, so success is the script's own last line.
    if r.returncode or "PROBLEM" in r.stdout or "\nsaved " not in r.stdout:
        print((r.stdout + r.stderr).strip()[-3000:])
        sys.exit("FreeCAD run failed")

if __name__ == "__main__":
    main(sys.argv[1:])
