"""The two-piece cases put together, step by step, and their O-ring grooves. Run with freecadcmd:

    NODE60_CASE=cover|clamshell|wedge_oring [NODE60_STEP_DIR=...] freecadcmd mechanical/two-piece/check.py

Reads each body's STEP (build/two-piece/<case>/ from Fusion, or the folder given: the reference solids are in
build/two-piece/reference) and the board's (build/joint/board.step, from board_step.py).

1. In place: the pieces against each other and against every board body. The only overlaps allowed are the eight
   wall connectors' flange seals, which Amphenol models uncompressed.
2. Every step of the assembly, as the README gives it, sampled along the way: the moving piece (or the board) may
   touch nothing but those seals.
3. The O-ring: the gland depth (groove bottom to the other piece) at points all round the loop, and the metal seat
   beside it.
4. Planted faults: the same tests must find a board out of place and a case moved off its seat.
Prints "two-piece <case>: ok" or the problems.
"""
import math
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import FreeCAD as App  # noqa: E402
import Part  # noqa: E402
import variants  # noqa: E402
import enclosure_geometry as geo  # noqa: E402

V = App.Vector
CASE = os.environ.get("NODE60_CASE", "cover")
MECH = HERE.parent
DIR = Path(os.environ.get("NODE60_STEP_DIR", MECH / "build" / "two-piece" / CASE))
P = variants.params(CASE)
S = geo.spec(geo.CURRENT)
B = S["board"]
bad = []


def solid(path):
    sh = Part.read(str(path))
    assert len(sh.Solids) == 1, f"{path}: {len(sh.Solids)} solids"
    return sh.Solids[0]


low, up = (solid(DIR / f"{os.environ.get('NODE60_STEP_PREFIX', '')}{n.lower()}.step") for n in variants.BODIES[CASE])
LOWN, UPN = variants.BODIES[CASE]
raw = Part.read(str(MECH / "build" / "joint" / "board.step")).Solids
pcb = max(raw, key=lambda q: q.BoundBox.XLength * q.BoundBox.YLength).BoundBox
shift = V(B["x0"] - pcb.XMin, B["y0"] - pcb.YMin, B["z0"] - pcb.ZMin)
parts = [q.translated(shift) for q in raw]
boxes = [q.BoundBox for q in parts]
tall = [i for i, b in enumerate(boxes) if b.ZMax > 35 and b.ZLength > 20]          # the eight wall connectors
assert len(tall) == 8, len(tall)


def label(i):
    b = boxes[i]
    return f"({b.Center.x:.0f}, {b.Center.y:.0f}) z {b.ZMin:.1f}..{b.ZMax:.1f}"


def hits(piece, d=V(0, 0, 0)):
    """{board body: overlap in mm3} with the piece moved by d relative to the board."""
    q = piece.translated(d)
    pb, out = q.BoundBox, {}
    for i, (sh, b) in enumerate(zip(parts, boxes)):
        if pb.intersect(b):
            v = q.common(sh).Volume
            if v > 0.01:
                out[i] = v
    return out


def seal_only(h, where):
    """Overlaps apart from the flange seals: a connector may reach into a wall only by its seal (at most 1.2 mm)."""
    other = {i: v for i, v in h.items() if i not in tall}
    if other:
        bad.append(f"{where}: " + ", ".join(f"{label(i)} {v:.2f} mm3" for i, v in other.items()))
    return other


def say(text):
    print("CHECK " + text, flush=True)


Z = V(0, 0, 0)
v = low.common(up).Volume
say(f"in place, {LOWN} against {UPN}: {v:.4f} mm3")
if v > 0.01:
    bad.append(f"pieces overlap {v:.3f} mm3")
home = {}
for name, piece in ((LOWN, low), (UPN, up)):
    h = home[name] = hits(piece)
    seal_only(h, f"in place, {name}")
    say(f"in place, {name} against the board: " + (", ".join(f"{label(i)} {x:.1f}" for i, x in sorted(h.items())) or "clear"))


def move(name, piece, path, fixed=None, seals=None):
    """The piece along `path` (positions relative to home, home last or not) against the board and the fixed piece.
    seals: the overlap the connectors may have at each position (None: none but at the last 1.2 mm)."""
    worst, tub, conn = {}, 0.0, {}
    for d in path:
        h = hits(piece, d)
        for i, x in h.items():
            (conn if i in tall else worst).setdefault(i, []).append((x, d))
        if fixed is not None:
            tub = max(tub, piece.translated(d).common(fixed).Volume)
    if worst:
        bad.append(f"{name}: " + ", ".join(f"{label(i)} up to {max(x for x, _ in r):.2f} mm3" for i, r in worst.items()))
    if tub > 0.01:
        bad.append(f"{name}: the pieces touch, {tub:.2f} mm3")
    say(f"{name}: {len(path)} positions, board parts " + ("clear" if not worst else "HIT") + (f", other piece {tub:.3f} mm3" if fixed is not None else ""))
    return conn


def line(a, b, step):
    n = max(1, math.ceil((b - a).Length / step))
    return [a + (b - a) * (k / n) for k in range(n + 1)]


def connectors(name, conn, limit):
    """What the wall connectors touch along a path: their seals only, which begin `limit` mm from home."""
    for i, r in conn.items():
        far = max(r, key=lambda t: t[1].Length)
        if far[1].Length > limit:
            bad.append(f"{name}: connector {label(i)} touched {far[1].Length:.2f} mm from home, {far[0]:.2f} mm3")
    reach = max((t[1].Length for r in conn.values() for t in r), default=0)
    say(f"{name}: the connectors touch only from {reach:.2f} mm before home (their seals)")


SLID = CASE in ("cover", "wedge_oring")
if SLID:
    T = S["insert"]["main_travel"]                                       # the board into the tub: the tub moves instead
    down = move("board lowered 15.1 mm north of home", low, line(V(0, -T, -40), V(0, -T, 0), 2.0))
    connectors("board lowered", down, 0.0)
    connectors("board slid south", move("board slid south into the front wall", low, line(V(0, -T, 0), Z, 0.5)), 1.2)
    back = S["parts"]["ATM13"]["shroud"] + S["insert"]["clear"]          # the cover: 13.4 mm north, held `ride` high
    r = P.get("ride", 0.0)
    connectors("cover lowered", move(f"cover lowered {back:.1f} mm north of home", up, line(V(0, back, 60), V(0, back, r), 2.0), low), 0.0)
    slide = move("cover slid south" + (f", held {r} mm high" if r else ""), up, line(V(0, back, r), V(0, 0, r), 0.25), low)
    connectors("cover slid south", slide, 1.6)
    if r:
        connectors("cover screwed down", move(f"cover pulled down {r} mm", up, line(V(0, 0, r), Z, 0.2), low), 1.0)
else:
    d = move("board lowered into the tray", low, line(V(0, 0, -40), Z, 1.0))
    far = max((t[1].Length for q in d.values() for t in q), default=0)
    say(f"board lowered into the tray: the flange seals rub down its rim over the last {far:.1f} mm")
    d = move("shell lowered over the board", up, line(V(0, 0, 40), Z, 0.5), low)
    far = max((t[1].Length for q in d.values() for t in q), default=0)
    say(f"shell lowered: the flange seals rub down its walls over the last {far:.1f} mm")
    for i, q in d.items():                                               # more than the seal's own thickness is the body
        grow = max(x for x, _ in q) / max(1e-9, home[UPN].get(i, 0))
        if grow > 1.6:
            bad.append(f"shell lowered: connector {label(i)} overlaps {grow:.1f} times its seal's")

# ---------------------------------------------------------------- the O-ring
X, W, YN, CR = P["outside_x"], P["wall"], P["outside_y"] - P["wall"], P["cavity_r"]
GL, GW, GD = P["groove_land"], P["groove_w"], P["groove_d"]
off = GL + GW / 2


def along(shape, p, d, span=80):
    """Distance from p along the unit vector d to the shape's nearest material, or None."""
    c = shape.common(Part.LineSegment(p, p + d * span).toShape())
    return min(((q.Point - p).Length for q in c.Vertexes), default=None)


def plan_run(pts, z_of):
    return [(V(x, y, z_of), V(0, 0, -1)) for x, y in pts]


loop = []                                   # (a point above the groove, the way down into it), all round
corner = lambda cx, cy, a0, a1, r: [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * k / 24)),      # noqa: E731
                                     cy + r * math.sin(math.radians(a0 + (a1 - a0) * k / 24))) for k in range(25)]
xw, xe, ys = W - off, X - W + off, W - off
front = corner(W + CR, W + CR, 180, 270, CR + off) + [(x, ys) for x in range(9, int(X - 8), 3)] + corner(X - W - CR, W + CR, 270, 360, CR + off)
TOPZ = 60.0
if SLID:
    KR = P["knee_r"]
    loop += plan_run(front, TOPZ)
    sides = [8 + 1.0 * k for k in range(int(YN - KR - 8) + 1)]
    for x in (xw, xe):
        loop += plan_run([(x, y) for y in sides], TOPZ)
        yc, zc = YN - KR, P.get("knee_cz", P["low_z"] - P["lid_t"] - KR)     # the north end's knee, then down the end
        a0 = 90 - math.degrees(math.atan(P.get("wedge_t2", 0)))
        for k in range(1, 12):
            a = math.radians(a0 * (1 - k / 12))
            n = V(0, math.cos(a), math.sin(a))
            loop.append((V(x, yc, zc) + n * (KR + 8), n * -1))
        r, cz = P["end_r"], P["end_rib_z"] - GL + P["end_r"]
        loop += [(V(x, YN + 8, zc - t * (zc - cz)), V(0, -1, 0)) for t in (0, 0.33, 0.66, 1)]
        cx = W - GL + r if x == xw else X - W + GL - r
        for k in range(1, 13):
            a = math.radians((180 if x == xw else 0) + (90 if x == xw else -90) * k / 12)
            loop.append((V(cx + (r + GW / 2) * math.cos(a), YN + 8, cz + (r + GW / 2) * math.sin(a)), V(0, -1, 0)))
    loop += [(V(x, YN + 8, P["end_rib_z"] - GL - GW / 2), V(0, -1, 0)) for x in range(9, int(X - 8), 3)]
else:
    north = corner(W + CR, YN - CR, 90, 180, CR + off) + [(x, YN + off) for x in range(9, int(X - 8), 3)] + corner(X - W - CR, YN - CR, 0, 90, CR + off)
    loop += plan_run(front + north + [(x, y) for x in (xw, xe) for y in range(8, int(YN - 5), 3)], TOPZ)

depth, open_, seat = [], [], 0.0
for p, n in loop:
    # the groove's bottom: the first material of the lower piece on the way in; then out from there to the other piece
    t = along(low, p, n)
    if t is None:
        bad.append(f"no groove under ({p.x:.1f}, {p.y:.1f}, {p.z:.1f})")
        continue
    g = p + n * t
    u = along(up, g + n * -1e-4, n * -1, 12)
    if u is None or u > 3:
        open_.append((99, g, n))
    else:                                                  # square to the surface, also on the slopes
        depth.append((up.distToShape(Part.Vertex(g))[0], g, n))
lo, hi = min(depth, key=lambda t: t[0]), max(depth, key=lambda t: t[0])
at = lambda t: f"({t[1].x:.1f}, {t[1].y:.1f}, {t[1].z:.1f})"      # noqa: E731
say(f"O-ring: {len(depth)} points round the loop, gland depth {lo[0]:.4f} at {at(lo)} to {hi[0]:.4f} at {at(hi)}; groove {GD}")
if hi[0] - GD > 0.005 or GD - lo[0] > 0.005:
    bad.append(f"gland depth {lo[0]:.3f} to {hi[0]:.3f} mm where {GD} is meant")
if SLID and open_:
    bad.append(f"{len(open_)} points of the loop have nothing pressing on the cord, first {at(open_[0])}")
if CASE == "wedge_oring":                                  # the last of the slide is with the cover on the cord
    least = []
    for name, i in (("front", len(front) // 2), ("side, first slope", len(front) + 30), ("side, second slope", len(front) + 75), ("north face", len(loop) - 30)):
        g, n = next((g, n) for q, g, n in depth if (g - loop[i][0]).cross(loop[i][1]).Length < 1e-6)
        n = (g - up.distToShape(Part.Vertex(g))[1][0][0]).normalize()     # square to the surface, into the tub
        crest, sl = g - n * 1.86, 0.0
        while sl < 12 and up.translated(V(0, sl, 0)).isInside(crest, 1e-4, True):
            sl += 0.05
        least.append(f"{name} {sl:.1f}")
    say("the cover first touches a cord at its thickest (1.86 mm) this far from home: " + ", ".join(least) + " mm")
if CASE == "clamshell":
    cut = [(P[f"{r}_x"], P["at13_w"] / 2, "front") for r in ("J904", "J905", "J906", "J907", "J908", "J909")] + \
          [(P[f"{r}_x"], P["atm13_w"] / 2, "north") for r in ("J912", "J903")]
    stray = [t for t in open_ if not any(abs(t[1].x - c) <= h + 0.01 for c, h, _ in cut)]
    say(f"O-ring: {len(open_)} points lie under the connectors' open cutouts, where nothing presses on the cord")
    if stray:
        bad.append(f"{len(stray)} other points have nothing pressing on the cord, first {at(stray[0])}")

# ---------------------------------------------------------------- the SurLok plugs and their cables on the closed case
REC = S["parts"]["receptacle"]
PL, Z0 = REC["plug"], REC["panel_z"] + REC["seal"] + REC["flange_t"] + 0.5
DIRS = {"N": (0, 1), "E": (1, 0), "W": (-1, 0), "S": (0, -1)}
gaps = []
for c in S["cutouts"]:                                        # as joint-study/check_fit.py places them
    for k in c.get("plug_dirs", []):
        dx, dy = DIRS[k]
        q = Part.makeBox(PL["width"], PL["back"] + PL["ahead"], PL["height"], V(-PL["width"] / 2, 0, 0))
        q.rotate(Z, V(0, 0, 1), {"N": 0, "W": 90, "S": 180, "E": -90}[k])
        q.translate(V(c["x"] - dx * PL["back"], c["y"] - dy * PL["back"], Z0))
        cable = Part.makeCylinder(5.5, 80, V(c["x"] + dx * PL["ahead"], c["y"] + dy * PL["ahead"], Z0 + PL["height"] - PL["width"] / 2), V(dx, dy, 0))
        for what, sh, least in (("plug", q, 0.5), ("cable", cable, 2.0)):
            g = up.distToShape(sh)[0]
            gaps.append((g, f"{c['ref']} {what} {k}"))
            if g < least:
                bad.append(f"{c['ref']} {what} pointing {k}: {g:.2f} mm from the {UPN}, {least} asked")
gaps.sort()
say("SurLok plugs and 11 mm cables, nearest to the case: " + ", ".join(f"{n} {g:.2f}" for g, n in gaps[:4]) + " mm")
h = S["cutout_types"]["SURLOK"]["flange"] / 2
for c in S["cutouts"]:
    if c["face"] == "top":
        g = min(abs(P["front_y1"] + 0 - (c["y"] - h)) if c["y"] - h >= P["front_y1"] else 0, 99)
        dx = max(P["hood_x0"] - (c["x"] + h), (c["x"] - h) - P["hood_x1"])
        dy = P["hood_y0"] - (c["y"] + h)
        g2 = max(dx, dy)
        if min(g, g2) < 2.0:
            bad.append(f"{c['ref']}'s flange: {g:.2f} mm to the band, {g2:.2f} to the hood")

# ---------------------------------------------------------------- planted faults
f1 = {i for i in hits(low, V(0, 0, 1.0)) if i not in tall}
f2 = {i for i in hits(up, V(0, 0, -6.0)) if i not in tall}
f3 = low.common(up.translated(V(0, 0, -0.1))).Volume
say(f"planted: {LOWN} 1 mm up touches {len(f1)} parts, {UPN} 6 mm down {len(f2)}, {UPN} 0.1 mm into its seat {f3:.0f} mm3")
if not (f1 and f2 and f3 > 10):
    bad.append("a planted fault was not found: the checks do not see")
for b in bad:
    print("PROBLEM " + b)
print(f"two-piece {CASE}: " + ("ok" if not bad else f"{len(bad)} PROBLEM(S)"))
