"""Versions 3 (wedge) and 4 (sealed) put together step by step, as check.py does it for 1 and 2, with how far apart the
faces that hold the wet bead are on the way in, and for 4 how far the mated plugs stay from the silicone rings. Run with
freecadcmd; reads the Fusion bodies in build/two-piece/<case>/, or liquid.py's solids with NODE60_REF=1.

    NODE60_CASE="wedge sealed" freecadcmd mechanical/two-piece/check_liquid.py"""
import os
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import FreeCAD as App
import Part
import variants
import enclosure_geometry as geo
V, M = App.Vector, HERE.parent / "build"
S = geo.spec(geo.CURRENT); B = S["board"]
REF = os.environ.get("NODE60_REF")
g = lambda case, n: Part.read(str(M / "two-piece" / "liquid" / f"{case}-{n}.step" if REF else M / "two-piece" / case / f"{n}.step")).Solids[0]
raw = Part.read(str(M / "joint" / "board.step")).Solids
bb = max(raw, key=lambda q: q.BoundBox.XLength * q.BoundBox.YLength).BoundBox
parts = [q.translated(V(B["x0"] - bb.XMin, B["y0"] - bb.YMin, B["z0"] - bb.ZMin)) for q in raw]
boxes = [q.BoundBox for q in parts]
tall = [i for i, b in enumerate(boxes) if b.ZMax > 35 and b.ZLength > 20]
bad = []


def hits(piece, d=V(0, 0, 0)):
    q = piece.translated(d); pb, out = q.BoundBox, {}
    for i, (sh, b) in enumerate(zip(parts, boxes)):
        if pb.intersect(b):
            v = q.common(sh).Volume
            if v > 0.01: out[i] = v
    return out


def walk(name, piece, path, fixed=None):
    worst, tub, first, peak = {}, 0, 0, (0, 0, 0)
    for d in path:
        for i, v in hits(piece, d).items():
            if i in tall:
                first = max(first, d.Length)
                if v > peak[0]: peak = (v, d.Length, i)
            else: worst[i] = max(worst.get(i, 0), v)
        if fixed is not None: tub = max(tub, piece.translated(d).common(fixed).Volume)
    for i, v in worst.items():
        bad.append(f"{name}: part at ({boxes[i].Center.x:.0f}, {boxes[i].Center.y:.0f}) z {boxes[i].ZMin:.1f}..{boxes[i].ZMax:.1f} {v:.2f} mm3")
    home = max((v for i, v in hits(piece).items() if i in tall), default=0)      # a seal's own overlap, pressed home
    if peak[0] > 1.6 * home + 1: bad.append(f"{name}: connector at ({boxes[peak[2]].Center.x:.0f}, {boxes[peak[2]].Center.y:.0f}) {peak[0]:.0f} mm3, {peak[1]:.1f} mm from home, its seal is {home:.0f}")
    if tub > 0.02: bad.append(f"{name}: pieces touch {tub:.2f} mm3")
    print(f"LCHK {name}: {len(path)} positions, parts {'HIT' if worst else 'clear'}, other piece {tub:.3f} mm3, connectors from {first:.2f} mm, at most {peak[0]:.0f} mm3 (home {home:.0f})", flush=True)


line = lambda a, b, n: [a + (b - a) * (k / n) for k in range(n + 1)]
O = V(0, 0, 0)
import math
PW, PS = variants.params("wedge"), variants.params("sealed")
ZF, SL = PW["wedge_z"], PW["wedge_t"]
W, X, YN = 3.0, S["outside"]["x"], S["outside"]["y"] - 3.0
for case in os.environ.get("NODE60_CASE", "wedge sealed").split():
    bad.clear()
    lo, up = (g(case, n.lower()) for n in variants.BODIES[case])
    v = lo.common(up).Volume
    print(f"LCHK {case}: pieces at home overlap {v:.4f} mm3, {lo.Volume/1000:.0f} + {up.Volume/1000:.0f} cm3")
    if v > 0.02: bad.append(f"overlap {v:.3f}")
    for n, q in (("lower", lo), ("upper", up)):
        h = hits(q); print(f"LCHK {case}: {n} at home: seals " + ", ".join(f"{h[i]:.0f}" for i in h if i in tall) + " mm3")
        bad += [f"{n} at home hits ({boxes[i].Center.x:.0f}, {boxes[i].Center.y:.0f}) z {boxes[i].ZMin:.1f}..{boxes[i].ZMax:.1f} {h[i]:.2f} mm3" for i in h if i not in tall]
    if case == "wedge":
        T, K = S["insert"]["main_travel"], 13.4
        walk("board in, lowered", lo, line(V(0, -T, -40), V(0, -T, 0), 16)); walk("board in, slid south", lo, line(V(0, -T, 0), O, 24))
        walk("cover lowered", up, line(V(0, K, 50), V(0, K, 0), 20), lo); walk("cover slid south", up, line(V(0, K, 0), O, 40), lo)
        for s in (13.4, 10, 6, 3, 1, 0.3, 0):
            q = up.translated(V(0, s, 0))
            pts = {"front": V(X / 2 + 3, -1.5, 0), "west": V(-1, 70, 0), "north end": None}
            row = []
            for n, p in pts.items():
                if p is None:
                    a = Part.Vertex(V(-1, YN, 3)); row.append(f"{n} {q.distToShape(a)[0]:.2f}")
                else:
                    z = ZF - SL * (p.y - W); row.append(f"{n} {q.distToShape(Part.Vertex(V(p.x, p.y, z)))[0]:.2f}")
            print(f"LCHK joint gap, cover {s:4.1f} mm from home: " + ", ".join(row) + " mm")
    else:
        walk("board lowered into the tray", lo, line(V(0, 0, -40), O, 30)); walk("shell lowered", up, line(V(0, 0, 40), O, 60), lo)
    for b in bad: print("LBAD " + b)
    f = [len([i for i in hits(lo, V(0, 0, 1)) if i not in tall]), len([i for i in hits(up, V(0, 0, -6)) if i not in tall])]
    print(f"LCHK {case}: planted faults found {f}; " + ("ok" if not bad and all(f) else "PROBLEMS"))
    rec = S["parts"]["receptacle"]; PL = rec["plug"]; Z0 = rec["panel_z"] + rec["seal"] + rec["flange_t"] + .5
    D = {"N": (0, 1), "E": (1, 0), "W": (-1, 0), "S": (0, -1)}; out = []
    for c in S["cutouts"]:
        for k in c.get("plug_dirs", []):
            dx, dy = D[k]; q = Part.makeBox(PL["width"], PL["back"] + PL["ahead"], PL["height"], V(-PL["width"] / 2, 0, 0))
            q.rotate(O, V(0, 0, 1), {"N": 0, "W": 90, "S": 180, "E": -90}[k]); q.translate(V(c["x"] - dx * PL["back"], c["y"] - dy * PL["back"], Z0))
            cb = Part.makeCylinder(5.5, 80, V(c["x"] + dx * PL["ahead"], c["y"] + dy * PL["ahead"], Z0 + PL["height"] - PL["width"] / 2), V(dx, dy, 0))
            out += [(up.distToShape(q)[0], f"{c['ref']} plug {k}"), (up.distToShape(cb)[0], f"{c['ref']} cable {k}")]
    print(f"LCHK {case}: plugs and cables " + ", ".join(f"{n} {v:.2f}" for v, n in sorted(out)[:4]))
