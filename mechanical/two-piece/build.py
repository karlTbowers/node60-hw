#!/usr/bin/env python3
"""Build one of the two-piece cases in Fusion as a design of its own beside node60-enclosure, and export it.

    python3 mechanical/two-piece/build.py <case> --scratch        # a new, unsaved design, to check
    python3 mechanical/two-piece/build.py <case> --create         # save it (refuses if it exists), link the board
    python3 mechanical/two-piece/build.py <case>                  # parameters only, as mechanical/build.py
    python3 mechanical/two-piece/build.py <case> --rebuild "why"  # built again from model.py, on the user's word;
                                                 # refuses if the design holds features model.py does not name

STEP goes to build/two-piece/<case>/, the saved design's archive to two-piece/<design>.f3d (committed). Fusion must be
running with its MCP server on. The three-piece design node60-enclosure is never opened for writing here.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MECH = HERE.parent
sys.path[:0] = [str(HERE), str(MECH), str(MECH / "fusion")]
import bridge  # noqa: E402
import variants  # noqa: E402

PROJECT, FOLDER, BOARD = "Default Project", "Node60", "node60-board"


def source(case, p, cfg):
    src = (MECH / "fusion" / "model.py").read_text()
    src = src.replace("__DATA__", repr({"params": p, "overrides": {}}), 1).replace("__CFG__", repr(cfg), 1)
    return src + "\n\n" + (HERE / "model.py").read_text().replace("__CASE__", case, 1) + "\n\n" + (HERE / "model_liquid.py").read_text() + "\n\n" + (HERE / "model_oring.py").read_text()


def fusion(src, **kw):
    try:
        out = bridge.run(src, **kw)
    except bridge.FusionError as e:
        sys.exit(f"{e}\nFusion run failed")
    print(out, flush=True)
    return out


def main(argv):
    case = argv[0]
    doc, bodies = variants.DOCUMENT[case], variants.BODIES[case]
    mode = next((m for m in ("scratch", "create", "rebuild") if f"--{m}" in argv), "update")
    if mode in ("update", "rebuild"):
        clean = (MECH / "fusion" / "clean.py").read_text()
        fusion(clean.replace("__CFG__", repr({"names": [doc, BOARD], "folder": FOLDER}), 1))
    p = variants.params(case)
    out = MECH / "build" / "two-piece" / case
    out.mkdir(parents=True, exist_ok=True)
    (out / "params.json").write_text(json.dumps({"case": case, "params": p}, indent=1) + "\n")
    f3d, ver = HERE / f"{doc}.f3d", HERE / f"{doc}.f3d.json"
    cfg = {"mode": mode, "project": PROJECT, "folder": FOLDER, "document": doc, "board": BOARD,
           "step": {n: str(out / f"{n.lower()}.step") for n in bodies}, "holes": str(out / "holes.json"),
           "f3d": None, "f3d_version": None, "close": mode == "scratch"}
    if mode == "rebuild":
        text = fusion(source(case, p, dict(cfg, mode="scratch", step={}, holes=None, list=True)))
        line = next(ln for ln in text.splitlines() if ln.startswith("LISTING"))
        cfg.update(known=json.loads(line[7:]), message=f"Rebuilt by mechanical/two-piece/model.py: {argv[argv.index('--rebuild') + 1]}")
    fusion(source(case, p, cfg))
    if mode == "scratch":
        return
    link = (MECH / "fusion" / "board.py").read_text()
    base = {"project": PROJECT, "folder": FOLDER, "board": BOARD, "document": doc, "bodies": bodies}
    fusion(link.replace("__CFG__", repr(dict(base, mode="link")), 1))
    fusion(link.replace("__CFG__", repr(dict(base, mode="fit")), 1), read_only=True)
    have = json.loads(ver.read_text())["version"] if ver.exists() and f3d.exists() else None
    text = fusion(source(case, p, dict(cfg, mode="update", f3d=str(f3d), f3d_version=have)))     # the archive, with the board's link
    version = next(int(ln.split()[-1]) for ln in text.splitlines() if ln.startswith("f3d version "))
    ver.write_text(json.dumps({"fusion": f"{PROJECT}/{FOLDER}/{doc}", "version": version}, indent=1) + "\n")


if __name__ == "__main__":
    main(sys.argv[1:])
