"""Meshes for the docs site's 3D pages (docs/src/mockups/node60-case.html): the current case and the five two-piece ones.

    python3 mechanical/build.py && python3 mechanical/board_step.py     # the model's STEP files, the board's
    freecadcmd mechanical/export_web.py

Reads build/{tub,northpanel,lid}.step (Fusion's exports, which build.py has just checked against their
reference solids), two-piece/step/ (the same for the two-piece cases, committed) and build/joint/board.step (the
production board: no bench-only parts), and writes to docs/public/models/, each a .bin (triangles) and a .json (what is
in it, and the facts the page shows): node60-case, node60-two-piece-1 to -5, and node60-board.bin, which they share.
The docs build has no FreeCAD, so the files are committed: run this again after a model or the board changes.

Mesh frame: the viewer's (x east, y up, z south), in mm, from the enclosure's (x east, y north, z up).
"""
import datetime
import json
import os
import struct
import sys
from array import array
from pathlib import Path

import FreeCAD as App
import MeshPart
import Part

HERE = Path(__file__).resolve().parent if "__file__" in globals() else Path("mechanical").resolve()
ROOT = HERE.parent
BUILD = HERE / "build"
OUT = ROOT / "docs" / "public" / "models"
sys.path.insert(0, str(ROOT / "scripts"))
import enclosure_geometry as geo  # noqa: E402
sys.path.insert(0, str(HERE))
import params as params_py  # noqa: E402

S = geo.spec(geo.CURRENT)
B = S["board"]
P = json.loads((BUILD / "params.json").read_text())
assert not P["overrides"], "build/params.json has overridden parameters: run mechanical/build.py first"
p = P["params"]
V = App.Vector


def mesh(shapes, tol, angle=None, blocks=False):
    """Triangles of the shapes. angle: a coarse mesh (MeshPart, radians) for the makers' detailed connector
    models; blocks: each shape as its bounding box, for the board's hundreds of small parts."""
    pos, idx = array("f"), array("I")
    for s in shapes:
        if blocks:
            b = s.BoundBox
            s = Part.makeBox(max(b.XLength, 0.05), max(b.YLength, 0.05), max(b.ZLength, 0.05), V(b.XMin, b.YMin, b.ZMin))
        if angle:
            m = MeshPart.meshFromShape(Shape=s, LinearDeflection=tol, AngularDeflection=angle, Relative=False)
            pts, tris = [q for q in m.Topology[0]], m.Topology[1]
        else:
            pts, tris = s.tessellate(tol)
        base = len(pos) // 3
        for q in pts:
            pos.extend((q.x, q.z, -q.y))
        for t in tris:
            idx.extend((base + t[0], base + t[1], base + t[2]))
    return pos, idx


case = {n: Part.read(str(BUILD / f"{n}.step")) for n in ("tub", "northpanel", "lid")}
board = Part.read(str(BUILD / "joint" / "board.step"))
pcb = max(board.Solids, key=lambda s: s.BoundBox.XLength * s.BoundBox.YLength)
bb = pcb.BoundBox
shift = V(B["x0"] - bb.XMin, B["y0"] - bb.YMin, B["z0"] - bb.ZMin)
groups = {"pcb": [], "busbars": [], "connectors": [], "parts": []}
bars = [(b["x0"], b["x1"], b["y0"], b["y1"]) for b in S["busbars"]]
for s in board.Solids:
    s = s.translated(shift)
    c, b = s.BoundBox.Center, s.BoundBox
    if s.isSame(pcb.translated(shift)) or (abs(b.XLength - bb.XLength) < 0.01 and abs(b.YLength - bb.YLength) < 0.01):
        groups["pcb"].append(s)
    elif any(abs(b.XMin - x0) < 0.5 and abs(b.XMax - x1) < 0.5 and abs(b.YMin - y0) < 0.5 and abs(b.YMax - y1) < 0.5 for x0, x1, y0, y1 in bars):
        groups["busbars"].append(s)
    elif b.ZLength > 20:
        groups["connectors"].append(s)
    else:
        groups["parts"].append(s)
assert len(groups["pcb"]) == 1 and len(groups["busbars"]) == len(bars) and len(groups["connectors"]) == 8, {k: len(v) for k, v in groups.items()}

assert sys.byteorder == "little"
OUT.mkdir(parents=True, exist_ok=True)


def pack(file, rows):
    """Write rows (name, label, colour, piece, shapes, tolerance, mesh options) to one .bin; returns their table."""
    blob, table = bytearray(), []
    for name, label, color, piece, shapes, tol, how in rows:
        pos, idx = mesh(shapes, tol, **how)
        entry = {"name": name, "label": label, "color": color, "piece": piece, "file": file,
                 "positions": [len(blob), len(pos)], "triangles": len(idx) // 3}
        blob += pos.tobytes()
        entry["indices"] = [len(blob), len(idx)]
        blob += idx.tobytes()
        table.append(entry)
    (OUT / file).write_bytes(bytes(blob))
    print(f"WEB {file}: {len(blob) / 1e6:.2f} MB, {sum(m['triangles'] for m in table)} triangles")
    return table


board_table = pack("node60-board.bin", (
    ("pcb", "Board", "#1f6b45", "board", groups["pcb"], 0.4, {"angle": 0.9}),
    ("busbars", "Busbars", "#b87333", "board", groups["busbars"], 0.1, {}),
    ("connectors", "Connectors", "#9aa0a6", "board", groups["connectors"], 0.4, {"angle": 0.9}),
    ("parts", "Parts", "#23262a", "board", groups["parts"], 0.3, {"blocks": True})))

rec = S["parts"]["receptacle"]
W = S["wall"]


def plugs_3d(upper):
    """The least distance from the upper piece to any mated SurLok plug or its cable, in every direction it may point,
    and which: in 3D, so with the slopes and rails that the page's own plan check leaves out."""
    pl, z0, out = rec["plug"], rec["panel_z"] + rec["seal"] + rec["flange_t"] + 0.5, []
    for c in S["cutouts"]:
        for k in c.get("plug_dirs", []):
            dx, dy = {"N": (0, 1), "E": (1, 0), "W": (-1, 0)}[k]
            q = Part.makeBox(pl["width"], pl["back"] + pl["ahead"], pl["height"], V(-pl["width"] / 2, 0, 0))
            q.rotate(V(0, 0, 0), V(0, 0, 1), {"N": 0, "W": 90, "E": -90}[k])
            q.translate(V(c["x"] - dx * pl["back"], c["y"] - dy * pl["back"], z0))
            cable = Part.makeCylinder(5.5, 80, V(c["x"] + dx * pl["ahead"], c["y"] + dy * pl["ahead"], z0 + pl["height"] - pl["width"] / 2), V(dx, dy, 0))
            way = {"N": "north", "E": "east", "W": "west"}[k]
            out += [(upper.distToShape(q)[0], f"{c['ref']}'s plug pointing {way}"), (upper.distToShape(cable)[0], f"{c['ref']}'s cable going {way}")]
    least = min(out)
    both = [w for d, w in out if d < least[0] + 0.01]
    return {"mm": round(least[0], 2), "what": " and ".join(both)}


tags = []
for c in S["cutouts"]:
    if c["face"] in ("front", "back"):
        part = S["parts"][c["type"]]
        y = W + part["panel"] if c["face"] == "front" else S["outside"]["y"] - W - part["panel"]
        tags.append({"text": f'{c["ref"]} {c["label"]}', "pos": [c["x"], B["z1"] + part["height"] + 4, -y], "group": "board"})


def write(name, pieces, q, upper, extra, seals=None, hood_y0=None, tol=0.05):
    """One case: pieces {name: (label, colour, shape)}, q its parameters, upper the name of the piece on top."""
    rows = [(n, label, color, n, [sh], tol, {}) for n, (label, color, sh) in pieces.items()]
    rows += [(n, n, "#d3382c", n, shapes, 0.1, {}) for n, shapes in (seals or {}).items()]
    table = pack(f"{name}.bin", rows) + board_table
    box = App.BoundBox()
    for _, _, sh in pieces.values():
        box.add(sh.BoundBox)
    vol = {n: sh.Volume / 1000 for n, (_, _, sh) in pieces.items()}
    facts = {
        "exported": datetime.date.today().isoformat(), "version": P["version"],
        "outside_mm": [round(box.XLength, 1), round(box.YLength, 1), round(box.ZLength, 1)],
        "volume_cm3": {n: round(v, 1) for n, v in vol.items()},
        "volume_total_cm3": round(sum(vol.values()), 1),
        "mass_kg_6061": round(sum(vol.values()) * 2.70 / 1000, 2),
        "walls_mm": {"sides": q["wall"] + q["rim"], "front": q["front_wall_t"], "north": q["north_wall_t"], "floor": q["floor_t"], "lid": q["lid_t"]},
        "screw": "M4",
        "board_mm": [round(B["x1"] - B["x0"], 1), round(B["y1"] - B["y0"], 1), round(B["z1"] - B["z0"], 1)],
        "inside_unchanged_from": "enclosure version 15",
        "travel_mm": {"board": S["insert"]["main_travel"], "panel": S["parts"]["ATM13"]["shroud"] + S["insert"]["clear"]},
        "plugs_3d": plugs_3d(pieces[upper][2]),
        "centre": [round(box.Center.x, 2), round(box.Center.z, 2), round(-box.Center.y, 2)],
        **extra,
    }
    # What the page needs to draw the lid receptacles, their cable plugs and the labels, and to check the plugs'
    # directions as scripts/check_surlok_clearance.py does: all from the placement scripts' spec.
    raised = [{k: r[k] for k in ("x0", "x1", "y0", "y1", "label")} for r in S["raised"]]
    for r in raised:
        if r["label"] == "T1S hood" and hood_y0 is not None:
            r["y0"] = hood_y0
    power = {
        "receptacle": {k: rec[k] for k in ("name", "contact_z", "panel_z", "seal", "flange_t", "front", "body_d", "stud", "flange")},
        "plug": rec["plug"],
        "terms": [{k: c[k] for k in ("ref", "label", "x", "y", "plug_dirs")} for c in S["cutouts"] if c.get("plug_dirs")],
        "raised": raised, "outside_v15": [S["outside"]["x"], S["outside"]["y"]], "tags": tags,
    }
    (OUT / f"{name}.json").write_text(json.dumps({"facts": facts, "power": power, "meshes": table}, indent=1) + "\n")
    print(f"WEB {name}: {facts['outside_mm']} mm, {facts['mass_kg_6061']} kg, plugs {facts['plugs_3d']}", flush=True)


TUB, PANEL, TOP = "#5b626a", "#6a727b", "#4d545c"
write("node60-case", {"tub": ("Tub", TUB, case["tub"]), "northpanel": ("North panel", PANEL, case["northpanel"]), "lid": ("Lid", TOP, case["lid"])},
      p, "lid", {"lid_screws": 22, "panel_screws": 9,
                 "slopes_deg": {"side walls": params_py.SLOPE_SIDE_DEG, "beside the hood": params_py.SLOPE_HOOD_DEG}})

sys.path.insert(0, str(HERE / "two-piece"))
import seals  # noqa: E402
import variants  # noqa: E402
for k, (name, prefix, screws, pins) in enumerate((("cover", "", (15, 9), 0), ("clamshell", "", (20, 0), 2),
                                                  ("wedge", "wedge-", (15, 9), 0), ("sealed", "sealed-", (20, 0), 2),
                                                  ("wedge_oring", "wedge-oring-", (15, 9), 0)), 1):
    low, up = variants.BODIES[name]
    shapes = {n: Part.read(str(HERE / "two-piece" / "step" / f"{prefix}{n.lower()}.step")).Solids[0] for n in (low, up)}
    q = variants.params(name)
    doc = variants.DOCUMENT[name]
    write(f"node60-two-piece-{k}", {low.lower(): (low, TUB, shapes[low]), up.lower(): (up, TOP, shapes[up])}, q, up.lower(),
          {"lid_screws": screws[0], "panel_screws": screws[1], "pins": pins, "design": doc,
           "design_version": json.loads((HERE / "two-piece" / f"{doc}.f3d.json").read_text())["version"], "ride_mm": q.get("ride", 0)},
          seals.CASES[name](shapes[up]), q["hood_y0"], 0.1)
