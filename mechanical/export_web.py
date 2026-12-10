"""Meshes of the current case for the docs site's 3D page (docs/src/mockups/node60-case.html).

    python3 mechanical/build.py && python3 mechanical/board_step.py     # the model's STEP files, the board's
    freecadcmd mechanical/export_web.py

Reads build/{tub,northpanel,lid}-freecad.step (the exports build.py has just checked against their
reference solids) and build/joint/board.step (the production board: no bench-only parts), and writes
docs/public/models/node60-case.bin (triangles) and node60-case.json (what is in it, and the facts the
page shows). The docs build has no FreeCAD, so both files are committed: run this again after the
model or the board changes.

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


case = {n: Part.read(str(BUILD / f"{n}-freecad.step")) for n in ("tub", "northpanel", "lid")}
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

OUT.mkdir(parents=True, exist_ok=True)
blob, table = bytearray(), []
for name, shapes, tol, color, label, how in (
        ("tub", [case["tub"]], 0.05, "#5b626a", "Tub", {}), ("northpanel", [case["northpanel"]], 0.05, "#6a727b", "North panel", {}),
        ("lid", [case["lid"]], 0.05, "#4d545c", "Lid", {}),
        ("pcb", groups["pcb"], 0.4, "#1f6b45", "Board", {"angle": 0.9}),
        ("busbars", groups["busbars"], 0.1, "#b87333", "Busbars", {}),
        ("connectors", groups["connectors"], 0.4, "#9aa0a6", "Connectors", {"angle": 0.9}),
        ("parts", groups["parts"], 0.3, "#23262a", "Parts", {"blocks": True})):
    pos, idx = mesh(shapes, tol, **how)
    entry = {"name": name, "label": label, "color": color, "piece": name if name in case else "board",
             "positions": [len(blob), len(pos)], "triangles": len(idx) // 3}
    blob += pos.tobytes()
    entry["indices"] = [len(blob), len(idx)]
    blob += idx.tobytes()
    table.append(entry)
    print(f"MESH {name}: {len(pos) // 3} points, {len(idx) // 3} triangles")
assert sys.byteorder == "little"
(OUT / "node60-case.bin").write_bytes(bytes(blob))

box = App.BoundBox()
for s in case.values():
    box.add(s.BoundBox)
vol = {n: s.Volume / 1000 for n, s in case.items()}
facts = {
    "exported": datetime.date.today().isoformat(),
    "version": P["version"],
    "outside_mm": [round(box.XLength, 1), round(box.YLength, 1), round(box.ZLength, 1)],
    "volume_cm3": {n: round(v, 1) for n, v in vol.items()},
    "volume_total_cm3": round(sum(vol.values()), 1),
    "mass_kg_6061": round(sum(vol.values()) * 2.70 / 1000, 2),
    "walls_mm": {"sides": p["wall"] + p["rim"], "front": p["front_wall_t"], "north": p["north_wall_t"], "floor": p["floor_t"], "lid": p["lid_t"]},
    "lid_screws": 19, "panel_screws": 9, "screw": "M4",
    "slopes_deg": {"side walls": params_py.SLOPE_SIDE_DEG, "beside the hood": params_py.SLOPE_HOOD_DEG},
    "board_mm": [round(B["x1"] - B["x0"], 1), round(B["y1"] - B["y0"], 1), round(B["z1"] - B["z0"], 1)],
    "inside_unchanged_from": "enclosure version 15",
    "travel_mm": {"board": S["insert"]["main_travel"], "panel": S["parts"]["ATM13"]["shroud"] + S["insert"]["clear"]},
    "centre": [round(box.Center.x, 2), round(box.Center.z, 2), round(-box.Center.y, 2)],
}
# What the page needs to draw the lid receptacles, their cable plugs and the labels, and to check the plugs'
# directions as scripts/check_surlok_clearance.py does: all from the placement scripts' spec.
rec = S["parts"]["receptacle"]
W = S["wall"]
tags = []
for c in S["cutouts"]:
    if c["face"] in ("front", "back"):
        part = S["parts"][c["type"]]
        y = W + part["panel"] if c["face"] == "front" else S["outside"]["y"] - W - part["panel"]
        tags.append({"text": f'{c["ref"]} {c["label"]}', "pos": [c["x"], B["z1"] + part["height"] + 4, -y], "group": "board"})
power = {
    "receptacle": {k: rec[k] for k in ("name", "contact_z", "panel_z", "seal", "flange_t", "front", "body_d", "stud", "flange")},
    "plug": rec["plug"],
    "terms": [{k: c[k] for k in ("ref", "label", "x", "y", "plug_dirs")} for c in S["cutouts"] if c.get("plug_dirs")],
    "raised": [{k: r[k] for k in ("x0", "x1", "y0", "y1", "label")} for r in S["raised"]],
    "outside_v15": [S["outside"]["x"], S["outside"]["y"]],
    "tags": tags,
}
(OUT / "node60-case.json").write_text(json.dumps({"facts": facts, "power": power, "meshes": table}, indent=1) + "\n")
print(f"WEB {len(blob) / 1e6:.2f} MB, {sum(m['triangles'] for m in table)} triangles")
