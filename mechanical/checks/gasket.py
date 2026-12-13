"""The gasket groove as the cord sees it, measured on the exported bodies (2026-12-12).

Run with freecadcmd after build.py:

    NODE60_STEP_DIR=mechanical/build freecadcmd mechanical/checks/gasket.py

Walks the groove's centre line round the case in steps of about 0.5 mm. At each step it finds the groove's
bottom (the top of the tub's or the panel's material there) and measures the shortest distance from it to the
lid in place: the gland depth the cord is squeezed into, which must be groove_d everywhere, also over the
slopes and their rounded knees. It also checks that the lid sits on the wall tops beside the groove (metal on
metal, the hard stop that sets the squeeze), that no two bodies overlap, and gives the loop's lengths for
ordering the cord. The cord's figures (Parker's O-Ring Handbook ORD 5700, Design Chart 4-2, AS568 -0xx:
1.78 +/- 0.08 mm) are in CORD below. Prints "gasket: ok" or "gasket: PROBLEM ...".
"""
import json
import math
import os
from pathlib import Path

import FreeCAD as App
import Part

V = App.Vector
MECH = Path(__file__).resolve().parent.parent
STEPS = Path(os.environ.get("NODE60_STEP_DIR", MECH / "build"))
P = json.loads((MECH / "build" / "params.json").read_text())["params"]
CORD, CORD_TOL = 1.78, 0.08                       # AS568 -0xx cross-section and its tolerance (Parker)
SILICONE_CTE, AL_CTE = 1.8e-4, 2.34e-5            # per K, linear (Parker Table 2-4: 1.0e-4 / F; aluminium 1.3e-5 / F)

body = {n: Part.read(str(STEPS / f"{n}.step")) for n in ("tub", "northpanel", "lid")}
walls = body["tub"].fuse(body["northpanel"])
lid = body["lid"]

W, X, YN = P["wall"], P["outside_x"], P["outside_y"] - P["wall"]
GL, GW, GD, CR = P["groove_land"], P["groove_w"], P["groove_d"], P["cavity_r"]
off = GL + GW / 2                                  # the centre line, out from the cavity's edge
rc = CR + off                                      # and its radius round the corners


def centre_line(step=0.5):
    """(x, y) round the loop, anticlockwise from the middle of the front run: straight runs and quarter circles
    about the cavity's corner centres."""
    c = [(W + CR, W + CR), (X - W - CR, W + CR), (X - W - CR, YN - CR), (W + CR, YN - CR)]
    pts = []
    for k in range(4):
        (ax, ay), (bx, by) = c[k], c[(k + 1) % 4]
        a0 = -90 + 90 * k                           # the outward normal of the run from corner k to k + 1
        nx, ny = math.cos(math.radians(a0)), math.sin(math.radians(a0))
        L = math.hypot(bx - ax, by - ay)
        n = max(1, int(L / step))
        pts += [(ax + nx * rc + (bx - ax) * i / n, ay + ny * rc + (by - ay) * i / n) for i in range(n)]
        n = max(1, int(rc * math.pi / 2 / step))
        pts += [(bx + rc * math.cos(math.radians(a0 + 90 * i / n)), by + rc * math.sin(math.radians(a0 + 90 * i / n)))
                for i in range(n)]
    return pts


def top_of(shape, x, y):
    """The highest point of the shape on the vertical through (x, y), or None."""
    line = Part.LineSegment(V(x, y, -50), V(x, y, 100)).toShape()
    hits = shape.common(line)
    zs = [v.Point.z for v in hits.Vertexes]
    return max(zs) if zs else None


problems = []
gaps, path, edge = [], [], []
for x, y in centre_line():
    zb = top_of(walls, x, y)
    if zb is None:
        problems.append(f"no wall under the groove at ({x:.2f}, {y:.2f})")
        continue
    d = lid.distToShape(Part.Vertex(V(x, y, zb)))[0]
    gaps.append((d, x, y, zb))
    path.append(V(x, y, zb))

lo, hi = min(gaps), max(gaps)
print(f"groove: {len(gaps)} points round the loop; gland depth (groove bottom to lid) {lo[0]:.4f} to {hi[0]:.4f} mm, "
      f"groove_d {GD} mm")
print(f"  shallowest at ({lo[1]:.2f}, {lo[2]:.2f}, z {lo[3]:.2f}), deepest at ({hi[1]:.2f}, {hi[2]:.2f}, z {hi[3]:.2f})")
if hi[0] - GD > 0.005 or GD - lo[0] > 0.005:
    problems.append(f"gland depth {lo[0]:.4f} to {hi[0]:.4f} mm where {GD} mm is meant")

# The lid on the wall tops beside the groove: the land inside and the strip outside, at every tenth point.
seat_gap = 0.0
for k, (d, x, y, zb) in enumerate(gaps):
    if k % 10:
        continue
    for frac in (-1, 1):                            # half a groove width plus 0.3 mm either side of the centre line
        # the outward normal in plan: from the nearest cavity-corner centre or straight run
        cx = min(max(x, W + CR), X - W - CR)
        cy = min(max(y, W + CR), YN - CR)
        nx, ny = x - cx, y - cy
        n = math.hypot(nx, ny)
        px, py = x + nx / n * frac * (GW / 2 + 0.3), y + ny / n * frac * (GW / 2 + 0.3)
        zt = top_of(walls, px, py)
        if zt is None:
            continue
        seat_gap = max(seat_gap, lid.distToShape(Part.Vertex(V(px, py, zt)))[0])
print(f"seat: the lid's largest gap to the wall top beside the groove {seat_gap:.4f} mm (0: metal on metal)")
if seat_gap > 0.005:
    problems.append(f"the lid stands {seat_gap:.4f} mm off the wall top beside the groove")

overlap = {f"{a}/{b}": body[a].common(body[b]).Volume for a, b in (("tub", "lid"), ("northpanel", "lid"), ("tub", "northpanel"))}
print("overlap mm3: " + ", ".join(f"{k} {v:.4f}" for k, v in overlap.items()))
if max(overlap.values()) > 0.01:
    problems.append("bodies overlap")

length = sum((path[i + 1] - path[i]).Length for i in range(len(path) - 1)) + (path[0] - path[-1]).Length
inner = length - 2 * math.pi * (GW / 2)            # each of the loop's four quarter turns in plan is shorter inside
area = math.pi * CORD ** 2 / 4
fill = area / (GW * GD)
grow = 3 * (SILICONE_CTE - AL_CTE) * 100           # volume, silicone against aluminium, 25 to 125 C
worst = math.pi * (CORD + CORD_TOL) ** 2 / 4 / ((GW - 0.05) * (GD - 0.05))
print(f"loop: groove centre line {length:.1f} mm along the bottom, inner edge about {inner:.1f} mm")
print(f"cord {CORD} mm: squeeze {(CORD - GD) / CORD * 100:.0f} % nominal, "
      f"{(CORD - CORD_TOL - GD - 0.05) / (CORD - CORD_TOL) * 100:.0f} to {(CORD + CORD_TOL - GD + 0.05) / (CORD + CORD_TOL) * 100:.0f} % "
      f"at +/-{CORD_TOL} cord and +/-0.05 groove; fill {fill * 100:.0f} % nominal, {worst * 100:.0f} % at the tightest, "
      f"{worst * (1 + grow) * 100:.0f} % at 125 C (silicone)")
print("gasket: ok" if not problems else "gasket: PROBLEM " + "; ".join(problems))
