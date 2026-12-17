#!/usr/bin/env python3
"""Bambu Studio projects for the two-piece cases' STL files (make_two_piece.py) and the board's (make_print.py), sliced once
to check them. Run after those:

    python3 mechanical/print/projects.py [board case1-tub ...]      # no names: all of them

For each piece a .3mf beside its .stl that opens in Bambu Studio with the H2D (0.4 mm nozzle), Bambu PLA Basic in black
(the board: green) and the fit model's process preset (this folder's .json, outer brim 5 mm) already set. The covers carry
a support blocker where the tub's walls and north end stand, so no tree's foot lands on a sealing face. Nothing is sliced in the project:
open it, check the plate type, slice, print. Case 1's two strips are on its tub's plate.

Uses the Bambu Studio app's own command line, with a data folder of its own (the user's settings are not touched), and
prints what the slicer gives for each: time, filament, support, and how near support comes to the O-ring's faces."""
import json
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT, TMP = HERE / "two-piece", HERE.parent / "build" / "print"
BLACK, GREEN = "#1A1A1A", "#00AE42"
PIECES = {                                      # name: (the STL files on its plate, its own first; PLA colour)
    "case1-tub": ([OUT / "case1-tub.stl", OUT / "case1-strips.stl"], BLACK),
    "case1-cover": ([OUT / "case1-cover.stl"], BLACK),
    "case5-tub": ([OUT / "case5-tub.stl"], BLACK),
    "case5-cover": ([OUT / "case5-cover.stl"], BLACK),
    "board": ([HERE / "stl" / "board.stl"], GREEN),
}
APP = Path("/Applications/BambuStudio.app/Contents")
PROFILES = APP / "Resources" / "profiles" / "BBL"
PRESET = HERE / "Node60 fit model 0.20mm @BBL H2D.json"
PLATE = "Textured PEI Plate"


def resolved(kind, name=None, path=None):
    """A preset with everything it inherits filled in: the command line does not follow `inherits`."""
    d = json.loads((path or next((PROFILES / kind).rglob(f"{name}.json"))).read_text())
    base = resolved(kind, d["inherits"]) if d.get("inherits") else {}
    for i in d.get("include", []):
        base.update({k: v for k, v in resolved(kind, i).items() if k not in ("name", "instantiation")})
    base.update({k: v for k, v in d.items() if k != "inherits"})
    return base


def bambu(args, cwd):
    r = subprocess.run([str(APP / "MacOS" / "BambuStudio"), "--datadir", str(cwd / "data"), "--debug", "4", *args],
                       cwd=cwd, capture_output=True, text=True)
    if "error, exit" in r.stdout + r.stderr:
        raise SystemExit((r.stdout + r.stderr)[-800:])
    return sorted(set(re.findall(r"warning_step=\d+, message=([^\n]+)|(Uncovered overhang region: [^\n]+)", r.stdout + r.stderr)))


def stl(path):
    """A binary STL as (vertices, triangles), equal corners joined."""
    import struct
    raw = path.read_bytes()
    n, seen, verts, tris = struct.unpack_from("<I", raw, 80)[0], {}, [], []
    for k in range(n):
        q = struct.unpack_from("<12f", raw, 84 + 50 * k)[3:]
        t = []
        for i in (0, 3, 6):
            p = tuple(round(c, 5) for c in q[i:i + 3])
            if p not in seen:
                seen[p] = len(verts)
                verts.append(p)
            t.append(seen[p])
        if len(set(t)) == 3:
            tris.append(t)
    return verts, tris


def project(src, dst, blocker=None):
    """The sliced project without its G-code (only a sliced export names the nozzles, which slicing it again needs), and
    with `blocker` (in the piece's own place on the plate) as a support-blocker part of its object."""
    with zipfile.ZipFile(src) as z:
        files = {n: z.read(n) for n in z.namelist() if not n.startswith("Metadata/plate_1.gcode")}
    cfg = files["Metadata/model_settings.config"].decode()
    files["Metadata/model_settings.config"] = cfg.replace('value="Metadata/plate_1.gcode"', 'value=""').encode()
    if blocker:
        add_blocker(files, blocker)
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for n, b in files.items():
            z.writestr(n, b)


def add_blocker(files, blocker):
    verts, tris = stl(blocker)
    sub = next(n for n in files if n.startswith("3D/Objects/"))
    body = files[sub].decode()
    mesh = "".join(f'     <vertex x="{x}" y="{y}" z="{z_}"/>\n' for x, y, z_ in verts)
    faces = "".join(f'     <triangle v1="{a}" v2="{b}" v3="{c}"/>\n' for a, b, c in tris)
    obj = (f'  <object id="90" p:UUID="00090000-81cb-4c03-9d28-80fed5dfa1dc" type="model">\n   <mesh>\n    <vertices>\n{mesh}    </vertices>\n'
           f'    <triangles>\n{faces}    </triangles>\n   </mesh>\n  </object>\n')
    files[sub] = body.replace(" </resources>", obj + " </resources>", 1).encode()
    main = files["3D/3dmodel.model"].decode()
    part = f'    <component p:path="/{sub}" objectid="90" p:UUID="00090000-b206-40ff-9872-83e8017abed1" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n'
    files["3D/3dmodel.model"] = main.replace("   </components>", part + "   </components>", 1).encode()
    cfg = files["Metadata/model_settings.config"].decode()
    piece = ('    <part id="90" subtype="support_blocker">\n      <metadata key="name" value="no support on the sealing faces"/>\n'
             '      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n'
             f'      <mesh_stat face_count="{len(tris)}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>\n    </part>\n')
    files["Metadata/model_settings.config"] = cfg.replace("  </object>", piece + "  </object>", 1).encode()


def read(gcode):
    """What the slicer made: time, grams, grams of support, and the support's path points with the piece's box."""
    feat, z, x, y, e, sup, lo, hi, info = "", 0.0, 0.0, 0.0, {}, [], [1e9] * 3, [-1e9] * 3, {}
    for ln in gcode.open():
        if ln.startswith("; FEATURE:"):
            feat = ln[11:].strip()
        elif ln.startswith("; Z_HEIGHT:"):
            z = float(ln[12:])
        elif "total estimated time:" in ln:
            info["time"] = ln.split("total estimated time:")[1].strip()
        elif ln.startswith(("G0 ", "G1 ", "G2 ", "G3 ")):
            v = dict((k, float(n)) for k, n in re.findall(r"([XYE])([-\d.]+)", ln))
            nx, ny = v.get("X", x), v.get("Y", y)
            if v.get("E", 0) > 0 and ("X" in v or "Y" in v):
                e[feat] = e.get(feat, 0) + v["E"]
                if "upport" in feat:
                    n = max(1, int(((nx - x) ** 2 + (ny - y) ** 2) ** 0.5))
                    sup += [(x + (nx - x) * k / n, y + (ny - y) * k / n, z) for k in range(1, n + 1)]
                elif feat == "Outer wall":
                    lo, hi = [min(a, b) for a, b in zip(lo, (nx, ny, z))], [max(a, b) for a, b in zip(hi, (nx, ny, z))]
            x, y = nx, ny
    g = lambda mm: mm * 3.14159 * (1.75 / 2) ** 2 / 1000 * 1.24         # noqa: E731  PLA, 1.75 mm
    info.update(grams=round(g(sum(e.values()))), support=round(g(sum(v for k, v in e.items() if "upport" in k))))
    return info, sup, lo, hi


def main(names):
    assert set(names) <= set(PIECES), f"pieces are {', '.join(PIECES)}"
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        machine, filament, process = resolved("machine", "Bambu Lab H2D 0.4 nozzle"), resolved("filament", "Bambu PLA Basic @BBL H2D"), resolved("process", path=PRESET)
        process["curr_bed_type"] = PLATE
        (t / "data").mkdir()
        for piece in names or PIECES:
            stls, colour = PIECES[piece]
            filament["filament_colour"] = filament["default_filament_colour"] = [colour]
            for n, d in (("machine", machine), ("filament", filament), ("process", process)):
                d["from"] = "system"
                (t / f"{n}.json").write_text(json.dumps(d))
            bambu(["--load-settings", f"{t}/machine.json;{t}/process.json", "--load-filaments", f"{t}/filament.json", "--arrange", "1", "--orient", "0", "--slice", "0",
                   "--outputdir", str(t), "--export-3mf", "p.3mf", *map(str, stls)], t)
            dst, blocker = stls[0].with_suffix(".3mf"), TMP / f"{piece}-blocker.stl"
            project(t / "p.3mf", dst, blocker if piece.endswith("cover") else None)
            out = t / piece
            out.mkdir()
            warned = bambu(["--slice", "0", "--outputdir", str(out), "--export-3mf", "s.3mf", str(dst)], t)      # the project itself, as opened
            info, sup, lo, hi = read(out / "plate_1.gcode")
            (TMP / f"{piece}-support.json").write_text(json.dumps({"support": sup[::3], "lo": lo, "hi": hi}))
            shutil.copy(out / "plate_1.gcode", TMP / f"{piece}.gcode")
            print(f"{piece}.3mf: {info.get('time')}, {info['grams']} g of PLA, {info['support']} g of it support; {dst.stat().st_size / 1e6:.1f} MB", flush=True)
            for w in warned:                                                # what the app would show beside the plate
                print("    WARNING " + "".join(w), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
