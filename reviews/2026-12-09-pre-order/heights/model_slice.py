"""Plan extent of the part of a STEP model above a height (CadQuery; the library's venv):

    ~/.cache/dropout/klt-venv/bin/python model_slice.py MODEL.step:ZMIN ...

Prints, per model, the box of the whole body and of what lies above ZMIN, in model coordinates (x right, y up, z out
of the board). check_heights.py holds the three results it uses.
"""
import sys, json, cadquery as cq
out = {}
for arg in sys.argv[1:]:
    path, zmin = arg.rsplit(':', 1); zmin = float(zmin)
    shp = cq.importers.importStep(path).val()
    pts = []
    for face in shp.Faces():
        v, _ = face.tessellate(0.05)
        pts += [(p.x, p.y, p.z) for p in v]
    allb = [min(p[i] for p in pts) for i in range(3)] + [max(p[i] for p in pts) for i in range(3)]
    hi = [p for p in pts if p[2] > zmin]
    hib = [min(p[i] for p in hi) for i in range(3)] + [max(p[i] for p in hi) for i in range(3)] if hi else None
    out[path.split('/')[-1]] = {"all": [round(v, 3) for v in allb], "above_%g" % zmin: [round(v, 3) for v in hib] if hib else None}
print(json.dumps(out, indent=1))
