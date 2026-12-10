#!/usr/bin/env python3
"""Write the lid as a SolidCraft command script (trial, 2026-12-09).

    python3 mechanical/trial-solidcraft/make_script.py     # -> lid.script.json, params-file.json

The same provisional lid as mechanical/freecad/model.py, feature for feature, with the same
parameter names. The parameter values in the script are only starting values: the run passes
build/params.json's through --params-file, so one script serves any version.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
data = json.loads((HERE.parent / "build" / "params.json").read_text())
p = data["params"]
RECEPTACLES = ("J910", "J911", "J901", "J902")
cmds = []


def c(command, **params):
    cmds.append({"command": command, "params": params})


def rect_feature(name, z, x0, x1, y0, y1, distance, operation, direction="positive"):
    c("sketch.create", plane="XY", name=f"{name}Sketch", offset=z)
    c("sketch.rectangle.two_point", p0=[x0, y0], p1=[x1, y1])
    c("sketch.solve")
    c("sketch.finish")
    c("solid.extrude", distance=distance, operation=operation, direction=direction, name=name)


for name, value in p.items():
    c("parameters.add", name=name, expression=f"{value} mm")
under = "low_z - lid_t"
rect_feature("LowPlate", under, "0 mm", "outside_x", "0 mm", "outside_y", "lid_t", "new")
rect_feature("FrontBand", under, "0 mm", "outside_x", "0 mm", "front_y1", "front_z - low_z + lid_t", "join")
rect_feature("FrontBandInside", "front_z - lid_t", "0 mm", "outside_x", "0 mm", "front_y1 - wall",
             "front_z - low_z", "cut", "negative")
rect_feature("Hood", under, "hood_x0", "hood_x1", "hood_y0", "outside_y", "hood_z - low_z + lid_t", "join")
rect_feature("HoodInside", "hood_z - lid_t", "hood_x0 + wall", "hood_x1 - wall", "hood_y0 + wall", "outside_y",
             "hood_z - low_z", "cut", "negative")

c("sketch.create", plane="XY", name="BossSketch", offset=under)
for ref in RECEPTACLES:
    for sx in "-+":
        for sy in "-+":
            c("sketch.circle.center", center=[f"{ref}_x {sx} rec_square / 2", f"{ref}_y {sy} rec_square / 2"], diameter="boss_d")
c("sketch.solve")
c("sketch.finish")
c("solid.extrude", distance="boss_h", operation="join", direction="negative", name="Bosses")

c("sketch.create", plane="XY", name="ReceptacleHoleSketch", offset="low_z")
for ref in RECEPTACLES:
    c("sketch.circle.center", center=[f"{ref}_x", f"{ref}_y"], diameter="rec_d")
c("sketch.solve")
c("sketch.finish")
c("solid.extrude", distance="lid_t", operation="cut", direction="negative", through_all=True, name="ReceptacleHoles")

(HERE / "lid.script.json").write_text(json.dumps({"commands": cmds}, indent=1) + "\n")
(HERE / "params-file.json").write_text(json.dumps({k: f"{v} mm" for k, v in p.items()}, indent=1) + "\n")
print(f"lid.script.json: {len(cmds)} commands; params-file.json: {len(p)} values ({data['version']})")
