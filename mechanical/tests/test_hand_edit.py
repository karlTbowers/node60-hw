#!/usr/bin/env python3
"""Do hand-made features survive a parameter update in Fusion?  python3 mechanical/tests/test_hand_edit.py

Builds the model in a new, unsaved Fusion design (the real one is not touched), adds a fillet and a recess the
scripts don't know about, as a person would by hand: a 1 mm radius on the lid's four receptacle holes (edges picked
from the generated geometry) and a 20 x 10 x 1 mm label recess sketched on the hood's top face. Then changes six
parameters (a receptacle moved 4 mm, the hood 2 mm wider, the lid 1 mm thicker, the walls 2 mm thicker, the floor
2 mm thinner, an output connector moved 1 mm), and back again.
Passes when after each change both hand features are still there and every feature of the design computes.
Needs Fusion running with its MCP server on (see mechanical/fusion/bridge.py).
"""
import json
import sys
from pathlib import Path

MECH = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(MECH))
sys.path.insert(0, str(MECH / "fusion"))
import subprocess  # noqa: E402

import bridge  # noqa: E402
from build import fusion_source  # noqa: E402

CHANGE = {"J901_x": 175.85, "hood_x0": 75.94, "lid_t": 5, "rim": 10, "floor_t": 6, "J906_x": 101.2}

TEST = '''

def hand_features(design, p):
    """Stand-in for a person editing the lid in Fusion."""
    comp = design.rootComponent.occurrences.itemByName("Lid:1").component
    body = comp.bRepBodies.item(0)
    edges = adsk.core.ObjectCollection.create()
    holes = [(p[f"{r}_x"], p[f"{r}_y"]) for r in ("J910", "J911", "J901", "J902")]
    for e in body.edges:                                # the receptacle holes' top rims (the lid's outer edges and
        g = e.geometry                                  # its rounds are the script's since 2026-12-12; a drill
        if g is None or g.curveType != adsk.core.Curve3DTypes.Circle3DCurveType:    # point's tip has no curve)
            continue
        c = g.center
        if abs(c.z / CM - p["low_z"]) < 1e-6 and abs(g.radius / CM - p["rec_d"] / 2) < 1e-6 \\
                and any(abs(c.x / CM - x) < 1e-6 and abs(c.y / CM - y) < 1e-6 for x, y in holes):
            edges.add(e)
    assert edges.count == 4, edges.count
    fl = comp.features.filletFeatures
    inp = fl.createInput()
    inp.edgeSetInputs.addConstantRadiusEdgeSet(edges, adsk.core.ValueInput.createByString("1 mm"), False)
    fl.add(inp).name = "HandFillet"
    top = max((f for f in body.faces if f.geometry.surfaceType == adsk.core.SurfaceTypes.PlaneSurfaceType
               and f.evaluator.getNormalAtPoint(f.pointOnFace)[1].z > 0.999999),
              key=lambda f: (round(f.pointOnFace.z, 4), f.centroid.y))
    sk = comp.sketches.addWithoutEdges(top)
    sk.name = "HandLabelSketch"
    c = sk.modelToSketchSpace(top.centroid)
    ls = sk.sketchCurves.sketchLines.addCenterPointRectangle(c, adsk.core.Point3D.create(c.x + 1.0, c.y + 0.5, 0))
    prof = sk.profiles.item(0)
    ext = comp.features.extrudeFeatures
    ei = ext.createInput(prof, adsk.fusion.FeatureOperations.CutFeatureOperation)
    o, z = sk.sketchToModelSpace(adsk.core.Point3D.create(0, 0, 0)), sk.sketchToModelSpace(adsk.core.Point3D.create(0, 0, 1))
    ei.setOneSideExtent(adsk.fusion.DistanceExtentDefinition.create(adsk.core.ValueInput.createByString("1 mm")),
                        NEG if z.z > o.z else POS)          # down into the hood, whichever way the face's sketch faces
    ei.participantBodies = [body]
    ext.add(ei).name = "HandLabel"
    print(f"hand: fillet on the lid's 4 receptacle holes, label recess on the hood's top face, lid volume {body.physicalProperties.volume * 1000:.3f} mm3")


def state(design, label):
    names = {design.timeline.item(i).name for i in range(design.timeline.count)}
    bad = problems(design)
    ok = not bad and {"HandFillet", "HandLabel"} <= names
    print(f"{label}: {'ok' if ok else 'FAILED'}", "; ".join(bad) if bad else "", "" if {"HandFillet", "HandLabel"} <= names else "hand features missing")
    report(design)
    return ok


def run(_context: str):
    app = adsk.core.Application.get()
    doc, design = build_new(app)
    try:
        p = DATA["params"]
        hand_features(design, p)
        ok = state(design, "with the hand features")
        up = design.userParameters
        for label, values in (("changed " + ", ".join(f"{k}={v}" for k, v in CHANGE.items()), CHANGE),
                              ("back to the placement scripts' values", {k: p[k] for k in CHANGE})):
            for k, v in values.items():
                up.itemByName(k).expression = f"{v} mm"
            design.computeAll()
            ok = state(design, label) and ok
        print("PASS: hand features survived" if ok else "FAILED")
    finally:
        doc.close(False)
'''

subprocess.run([sys.executable, MECH / "params.py"], check=True, capture_output=True)
data = json.loads((MECH / "build" / "params.json").read_text())
src = fusion_source(data, {"mode": "scratch"}) + f"\nCHANGE = {CHANGE!r}\n" + TEST
try:
    out = bridge.run(src)
except bridge.FusionError as e:
    sys.exit(f"Fusion: {e}")
print(out)
sys.exit(0 if "PASS:" in out else 1)
