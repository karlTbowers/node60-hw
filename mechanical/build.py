#!/usr/bin/env python3
"""Bring the enclosure model up to date with the placement scripts and export it.

The model is an Autodesk Fusion design (user, 2026-12-11: Fusion replaces FreeCAD). Fusion must be running with
its MCP server on (Preferences > General > API > Fusion MCP Server); mechanical/fusion/bridge.py sends it
mechanical/fusion/model.py.

    python3 mechanical/build.py                  # parameters -> the Fusion design -> STEP, .f3d -> check
    python3 mechanical/build.py --create         # first time only: build and save the design
    python3 mechanical/build.py --scratch [--step-dir D] [name=value ...]   # a what-if in a new, unsaved design
    python3 mechanical/build.py --board          # the board: STEP from KiCad -> node60-board -> linked -> fit check
    python3 mechanical/build.py --save-as NAME   # a design of its own beside node60-enclosure, to try things in
                                                 # by hand; refuses if NAME exists
    python3 mechanical/build.py --rebuild REV "why"   # only on the user's word: the three bodies built again from
                                                 # this model.py, if nothing in the design is beyond what
                                                 # model.py at git revision REV makes (no hand-made feature);
                                                 # REV may also be a folder holding fusion/model.py and params.py

Every run starts by discarding unsaved changes in node60-enclosure and node60-board (fusion/clean.py; user,
2026-12-15: always start from a clean state, without asking), so a design that was only looked at does not
stop the build.

The design is edited by hand and by script; this only ever writes its user parameters. Exports go to
build/{tub,northpanel,lid}.step (or --step-dir; copied to step/, which is committed) and, for the design itself, node60-enclosure.f3d with
node60-enclosure.f3d.json (the design's version it holds), both committed; the archive is written again only
when the version in Fusion has moved on, since Fusion never writes the same archive twice. Each body is then checked against its reference solid (checks/against_reference.py, run with
freecadcmd: FreeCAD is still the geometry kernel for the checks and the drawings, not the model).
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

MECH = Path(__file__).resolve().parent
sys.path.insert(0, str(MECH / "fusion"))
import bridge  # noqa: E402

FREECADCMD = "/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd"
KICAD_PY = "/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3"   # has pcbnew
PROJECT, FOLDER, DOCUMENT = "Default Project", "Node60", "node60-enclosure"     # where the design lives in Fusion
BOARD = "node60-board"                            # the production board's design, linked into DOCUMENT
F3D = MECH / "node60-enclosure.f3d"
F3D_VERSION = MECH / "node60-enclosure.f3d.json"      # which version of the design F3D holds
BODIES = ("Tub", "NorthPanel", "Lid")
STEP = MECH / "step"                                # the case's STEP, committed (build/ is not)


def fusion_source(data, cfg):
    src = (MECH / "fusion" / "model.py").read_text()
    return src.replace("__DATA__", repr(data), 1).replace("__CFG__", repr(cfg), 1)


def check(step_dir):
    r = subprocess.run([FREECADCMD, str(MECH / "checks" / "against_reference.py")], capture_output=True, text=True,
                       env=dict(os.environ, NODE60_STEP_DIR=str(step_dir)))
    keep = ("tub:", "northpanel:", "lid:", "  extra", "  missing", "  the difference", "  (inside", "  beyond", "  in the cones", "  the cut", "  tub:", "  northpanel:", "  lid:", "reference:")
    print("\n".join(line for line in r.stdout.splitlines() if line.startswith(keep)), flush=True)
    return "reference: ok" in r.stdout


def clean():
    """Discard unsaved changes in the designs the scripts write (user, 2026-12-15), before anything else."""
    src = (MECH / "fusion" / "clean.py").read_text()
    cfg = {"names": [DOCUMENT, BOARD], "folder": FOLDER}
    try:
        print(bridge.run(src.replace("__CFG__", repr(cfg), 1)), flush=True)
    except bridge.FusionError as e:
        print(e)
        sys.exit("Fusion run failed (clean)")


def board():
    """The board after a placement change: KiCad's STEP (board_step.py), a new version of the board design, the
    enclosure's link moved to it, then every board body against the case."""
    sys.path.insert(0, str(MECH.parent / "scripts"))
    import enclosure_geometry as geo
    subprocess.run([sys.executable, MECH / "board_step.py"], check=True)
    subprocess.run([sys.executable, MECH / "params.py"], check=True, capture_output=True)
    subprocess.run([KICAD_PY, MECH / "exposed_copper.py"], check=True)              # the test points, as copper
    subprocess.run([FREECADCMD, MECH / "testpoints_step.py"], check=True, env={**os.environ, "LC_ALL": "en_US.UTF-8",
                   "LANG": "en_US.UTF-8", "PYTHONUTF8": "1"}, stdout=subprocess.DEVNULL)
    b = geo.spec(geo.CURRENT)["board"]
    src = (MECH / "fusion" / "board.py").read_text()
    out = []
    for mode in ("board", "link", "fit"):
        cfg = {"mode": mode, "project": PROJECT, "folder": FOLDER, "board": BOARD, "document": DOCUMENT,
               "step": str(MECH / "build" / "joint" / "board.step"), "corner": (b["x0"], b["y0"], b["z0"]),
               "testpoints": str(MECH / "build" / "joint" / "testpoints.step")}
        try:
            text = bridge.run(src.replace("__CFG__", repr(cfg), 1), read_only=mode == "fit")
        except bridge.FusionError as e:
            print(e)
            sys.exit(f"Fusion run failed ({mode})")
        print(text, flush=True)
        out.append(text)
    print("then run build.py, so node60-enclosure.f3d follows the enclosure's new version")


def known_features(rev):
    """What model.py at git revision `rev` makes: built in a scratch design and listed, for --rebuild. `rev` may be a
    folder holding a copy of fusion/model.py and params.py instead (a design built from files never committed)."""
    if Path(rev).is_dir():
        old, old_params = (Path(rev) / "fusion" / "model.py").read_text(), (Path(rev) / "params.py").read_text()
    else:
        old = subprocess.run(["git", "show", f"{rev}:mechanical/fusion/model.py"], capture_output=True, text=True,
                             check=True, cwd=MECH).stdout
        old_params = subprocess.run(["git", "show", f"{rev}:mechanical/params.py"], capture_output=True, text=True,
                                    check=True, cwd=MECH).stdout
    ns = {"__file__": str(MECH / "params.py"), "__name__": "params_at_rev"}   # that revision's parameters, as it ran
    exec(compile(old_params, f"{rev}:mechanical/params.py", "exec"), ns)
    data = {"params": ns["params"](json.loads((MECH / "build" / "params.json").read_text())["version"]), "overrides": {}}
    cfg = {"mode": "scratch", "list": True, "step": {}, "f3d": None, "close": True}
    src = old.replace("__DATA__", repr(data), 1).replace("__CFG__", repr(cfg), 1)
    if "LISTING" not in src:                       # model.py from before listing(): add it
        src = src.replace('        print(f"built a scratch design ({doc.name}), not saved")\n',
                          '        print(f"built a scratch design ({doc.name}), not saved")\n'
                          '        print("LISTING" + json.dumps(_listing(design)))\n', 1)
        src += """
def _listing(design):
    root, out = design.rootComponent, {}
    for name in BODIES:
        c = root.occurrences.itemByName(f"{name}:1").component
        out[name] = {"features": [c.features.item(k).name for k in range(c.features.count)],
                     "sketches": [c.sketches.item(k).name for k in range(c.sketches.count)]}
    tl = design.timeline
    out["timeline"] = [tl.item(i).name for i in range(tl.count)]
    return out
"""
    out = bridge.run(src)
    line = next(ln for ln in out.splitlines() if ln.startswith("LISTING"))
    return json.loads(line[len("LISTING"):])


def main(argv):
    clean()
    if "--board" in argv:
        return board()
    mode = ("create" if "--create" in argv else "scratch" if "--scratch" in argv
            else "rebuild" if "--rebuild" in argv else "update")
    sets = [a for a in argv if "=" in a]
    if sets and mode != "scratch":
        sys.exit("name=value overrides are for --scratch: the design itself takes only the placement scripts' values")
    save_as = argv[argv.index("--save-as") + 1] if "--save-as" in argv else None   # a design of its own, to try
    if save_as:                                                                     # things in by hand (2026-12-12)
        mode = "create"
    step_dir = (Path(argv[argv.index("--step-dir") + 1]).resolve() if "--step-dir" in argv
                else MECH / "build" / save_as if save_as else MECH / "build")
    step_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, MECH / "params.py", *sets], check=True)
    data = json.loads((MECH / "build" / "params.json").read_text())
    cfg = {"mode": mode, "project": PROJECT, "folder": FOLDER, "document": save_as or DOCUMENT,
           "step": {n: str(step_dir / f"{n.lower()}.step") for n in BODIES},
           "holes": str(step_dir / "holes.json"),
           "f3d": None if mode == "scratch" or save_as else str(F3D), "close": mode == "scratch",
           "f3d_version": json.loads(F3D_VERSION.read_text())["version"] if F3D_VERSION.exists() and F3D.exists() else None}
    if mode == "rebuild":
        i = argv.index("--rebuild")
        rev, why = argv[i + 1], argv[i + 2]
        cfg.update(known=known_features(rev), board=BOARD, message=f"Rebuilt by mechanical/fusion/model.py: {why}")
    try:
        out = bridge.run(fusion_source(data, cfg))
    except bridge.FusionError as e:
        print(e)
        sys.exit("Fusion run failed")
    print(out, flush=True)
    version = next((int(ln.split()[-1]) for ln in out.splitlines() if ln.startswith("f3d version ")), None)
    if version is not None and version != cfg["f3d_version"]:
        F3D_VERSION.write_text(json.dumps({"fusion": f"{PROJECT}/{FOLDER}/{DOCUMENT}", "version": version}, indent=1) + "\n")
    if data["overrides"]:
        print("reference check skipped: parameters are overridden")
    elif not check(step_dir):
        sys.exit("the model differs from its reference solids")
    elif mode != "scratch" and not save_as:                     # the committed copies (user, 2026-12-15)
        STEP.mkdir(exist_ok=True)
        for n in BODIES:
            shutil.copyfile(step_dir / f"{n.lower()}.step", STEP / f"{n.lower()}.step")
        print(f"copied the three bodies' STEP to {STEP.relative_to(MECH.parent)}/")
    if sets:
        subprocess.run([sys.executable, MECH / "params.py"], check=True, capture_output=True)   # the real parameters back


if __name__ == "__main__":
    main(sys.argv[1:])
