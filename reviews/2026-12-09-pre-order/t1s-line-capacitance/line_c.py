#!/usr/bin/env python3
"""Capacitance the board's own copper adds to the T1S line (an estimate from geometry).

Run with KiCad's Python:  python3 line_c.py ../../../node60.kicad_pcb [end|drop]

For each line (P, N) it adds up, to the planes:
  tracks      microstrip over the next plane (Hammerstad and Jensen), by layer and width
  SMD pads    parallel plate to the next plane, plus a fringe allowance
  plated pins and vias   Johnson and Graham's via formula with the clearance measured on each plane
and then gives the capacitance across the line (the two lines' capacitances to the planes in series,
plus the coupling of the parallel runs). Component bodies, solder mask and the connectors themselves
are not counted. Every figure is an estimate: tracks about +/-15 %, pads +/-30 %, pins and vias +/-50 %.
"""
import math
import sys
import pcbnew

mm = pcbnew.ToMM
MM = pcbnew.FromMM
E0 = 8.854e-3          # pF/mm
C0 = 0.299792          # mm/ps

BOARD = sys.argv[1]
STATE = sys.argv[2] if len(sys.argv) > 2 else "end"   # which termination legs the relay connects
b = pcbnew.LoadBoard(BOARD)

# stackup from the board file (thickness mm, epsilon_r), top to bottom
import re
text = open(BOARD).read()
blk = text[text.index("(stackup"):text.index("(copper_finish")]
stack = []
for m in re.finditer(r'\(layer "([^"]+)"(.*?)\n\t\t\t\)', blk, re.S):
    name, body = m.group(1), m.group(2)
    th = re.search(r"\(thickness ([\d.]+)", body)
    er = re.search(r"\(epsilon_r ([\d.]+)", body)
    if name.endswith(".Cu"):
        stack.append(("cu", name.split(".")[0], float(th.group(1))))
    elif name.startswith("dielectric"):
        stack.append(("di", None, float(th.group(1)), float(er.group(1))))
cu = [s for s in stack if s[0] == "cu"]
di = [s for s in stack if s[0] == "di"]
H_OUT, ER_OUT, T_OUT = di[0][2], di[0][3], cu[0][2]
T_BOARD = sum(s[2] for s in stack)
ER_MEAN = sum(s[2] * s[3] for s in di) / sum(s[2] for s in di)

LEG = {"end": ("/T1S/T1S_P_END", "/T1S/T1S_N_END"), "drop": ("/T1S/T1S_P_DROP", "/T1S/T1S_N_DROP")}[STATE]
LINES = {
    "P": ["/T1S_P", "/T1S/T1S_CMC_P", "/T1S/T1S_PHY_P", LEG[0]],
    "N": ["/T1S_N", "/T1S/T1S_CMC_N", "/T1S/T1S_PHY_N", LEG[1]],
}
PLANE_OF = {"F": "In1", "B": "In4"}

fills = {}
for z in b.Zones():
    if z.GetIsRuleArea():
        continue
    for lid in z.GetLayerSet().Seq():
        fills.setdefault(b.GetLayerName(lid).split(".")[0], []).append(z.GetFilledPolysList(lid))


def filled(layer, x, y):
    p = pcbnew.VECTOR2I(MM(x), MM(y))
    return any(f.Contains(p) for f in fills.get(layer, []))


def frac_track(layer, x1, y1, x2, y2):
    n = max(1, int(math.hypot(x2 - x1, y2 - y1) / 0.1))
    return sum(filled(layer, x1 + (x2 - x1) * (i + 0.5) / n, y1 + (y2 - y1) * (i + 0.5) / n) for i in range(n)) / n


def frac_pad(layer, pad):
    bb = pad.GetBoundingBox()
    x0, y0, x1, y1 = mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())
    n = 6
    return sum(filled(layer, x0 + (x1 - x0) * (i + 0.5) / n, y0 + (y1 - y0) * (j + 0.5) / n)
               for i in range(n) for j in range(n)) / n ** 2


def microstrip(w, h=H_OUT, er=ER_OUT, t=T_OUT):
    """Z0 (ohm) and C' (pF/mm) of a track over a plane; Hammerstad and Jensen with a thickness term."""
    we = w + t / math.pi * (1 + math.log(2 * h / t))
    u = we / h
    ee = (er + 1) / 2 + (er - 1) / 2 / math.sqrt(1 + 12 / u)
    if u <= 1:
        ee += (er - 1) / 2 * 0.04 * (1 - u) ** 2
        z0 = 60 / math.sqrt(ee) * math.log(8 / u + u / 4)
    else:
        z0 = 120 * math.pi / (math.sqrt(ee) * (u + 1.393 + 0.667 * math.log(u + 1.444)))
    return z0, math.sqrt(ee) / (C0 * z0), ee


def plate(a, bb, h=H_OUT, er=ER_OUT):
    return E0 * er * a * bb / h


def clearance(layer, x, y, r0):
    """Smallest radius at which the layer's fill is met round (x, y), looked for on 24 bearings."""
    best = None
    for k in range(24):
        a = 2 * math.pi * k / 24
        r = r0
        while r < r0 + 3.0:
            if filled(layer, x + r * math.cos(a), y + r * math.sin(a)):
                best = r if best is None else min(best, r)
                break
            r += 0.02
    return best


def barrel(d_pad, antipads):
    """Johnson and Graham: C = 0.0555 er T D1 / (D2 - D1) pF (mm), with T shared out between the planes met."""
    if not antipads:
        return 0.0
    share = T_BOARD / 4          # four inner planes on this board
    return sum(0.0555 * ER_MEAN * share * d_pad / (d2 - d_pad) for d2 in antipads)


rows = {"P": [], "N": []}
segs = {"P": [], "N": []}
for line, nets in LINES.items():
    for t in b.GetTracks():
        if t.GetNetname() not in nets:
            continue
        if t.GetClass() == "PCB_VIA":
            x, y = mm(t.GetPosition().x), mm(t.GetPosition().y)
            d = mm(t.GetWidth(pcbnew.F_Cu))
            anti = []
            for lay in ("In1", "In2", "In3", "In4"):
                r = clearance(lay, x, y, d / 2)
                if r is not None:
                    anti.append(2 * r)
            rows[line].append((f"via at ({x:.2f}, {y:.2f}), {d:.2f} mm pad, clearances to {len(anti)} planes "
                               + "/".join(f"{(a - d) / 2:.2f}" for a in anti), barrel(d, anti)))
        else:
            lay = b.GetLayerName(t.GetLayer()).split(".")[0]
            s, e = t.GetStart(), t.GetEnd()
            segs[line].append((lay, mm(s.x), mm(s.y), mm(e.x), mm(e.y), mm(t.GetWidth()), mm(t.GetLength())))
    # tracks by layer and width
    groups = {}
    for lay, x1, y1, x2, y2, w, ln in segs[line]:
        fr = frac_track(PLANE_OF[lay], x1, y1, x2, y2)
        g = groups.setdefault((lay, w), [0.0, 0.0])
        g[0] += ln
        g[1] += ln * fr
    for (lay, w), (ln, over) in sorted(groups.items()):
        z0, cp, ee = microstrip(w)
        rows[line].append((f"{ln:.1f} mm of {w} mm track on {lay}.Cu, {over:.1f} mm of it over {PLANE_OF[lay]}'s fill "
                           f"({z0:.0f} ohm, {cp * 1e3:.0f} fF/mm)", cp * over))
    # pads
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetNetname() not in nets:
                continue
            x, y = mm(p.GetPosition().x), mm(p.GetPosition().y)
            a, bb = mm(p.GetSize().x), mm(p.GetSize().y)
            name = f"{f.GetReference()} pad {p.GetNumber()}"
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
                anti = []
                for lay in ("In1", "In2", "In3", "In4"):
                    r = clearance(lay, x, y, a / 2)
                    if r is not None:
                        anti.append(2 * r)
                c = barrel(a, anti)    # the pin has a pad of this size on every layer, each facing its plane's edge
                rows[line].append((f"{name}, plated pin, {a} mm pad, clearances to the planes "
                                   + "/".join(f"{(d2 - a) / 2:.2f}" for d2 in anti) + " mm", c))
            else:
                lay = f.GetLayerName().split(".")[0]
                fr = frac_pad(PLANE_OF[lay], p)
                # where the next plane is cut away the pad sees the one after it (In2 under In1, In3 under In4)
                far = plate(a, bb, H_OUT + cu[1][2] + di[1][2], (H_OUT * ER_OUT + di[1][2] * di[1][3]) / (H_OUT + di[1][2]))
                rows[line].append((f"{name}, {a} x {bb} mm on {lay}.Cu, {fr * 100:.0f} % over {PLANE_OF[lay]}'s fill",
                                   plate(a, bb) * fr + far * (1 - fr)))

# coupled length: P segments on an outer layer with an N segment alongside within 0.4 mm centre to centre
def dist(px, py, seg):
    _, x1, y1, x2, y2, _, _ = seg
    dx, dy = x2 - x1, y2 - y1
    l2 = dx * dx + dy * dy
    u = 0 if l2 == 0 else max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / l2))
    return math.hypot(px - x1 - u * dx, py - y1 - u * dy)

coupled = 0.0
for seg in segs["P"]:
    lay, x1, y1, x2, y2, w, ln = seg
    n = max(1, int(ln / 0.1))
    for i in range(n):
        u = (i + 0.5) / n
        px, py = x1 + u * (x2 - x1), y1 + u * (y2 - y1)
        if any(s[0] == lay and dist(px, py, s) < 0.40 for s in segs["N"]):
            coupled += ln / n
z0, cself, ee = microstrip(0.165)
zodd = z0 * (1 - 0.48 * math.exp(-0.96 * 0.15 / H_OUT))       # IPC-2141 edge-coupled microstrip
codd = math.sqrt(ee * 0.93) / (C0 * zodd)                     # odd mode sees a little more air
c_couple = (codd / 2 - cself / 2) * coupled

FRINGE = 1.2      # allowance on the SMD pads' parallel-plate figure
tot = {}
print(f"Board {BOARD}, relay in the {STATE} state")
print(f"Outer dielectric {H_OUT} mm, er {ER_OUT}; outer copper {T_OUT} mm; board {T_BOARD:.2f} mm\n")
for line in ("P", "N"):
    print(f"Line {line}, to the planes")
    kinds = {"tracks": 0.0, "SMD pads": 0.0, "pins and vias": 0.0}
    for text, c in sorted(rows[line], key=lambda r: -r[1]):
        k = "tracks" if "track" in text else ("pins and vias" if ("plated pin" in text or text.startswith("via")) else "SMD pads")
        cc = c * FRINGE if k == "SMD pads" else c
        kinds[k] += cc
        print(f"  {cc:5.2f} pF  {text}")
    tot[line] = kinds
    print("  " + ", ".join(f"{k} {v:.2f} pF" for k, v in kinds.items()) + f"; sum {sum(kinds.values()):.2f} pF\n")

cp, cn = sum(tot["P"].values()), sum(tot["N"].values())
across = cp * cn / (cp + cn)
print(f"Across the line: {cp:.2f} pF and {cn:.2f} pF in series = {across:.2f} pF")
print(f"  parallel runs: {coupled:.1f} mm coupled at 0.15 mm (Zdiff about {2 * zodd:.0f} ohm) add about {c_couple:.2f} pF")
print(f"  board copper across the line, about {across + c_couple:.1f} pF")
for k in ("tracks", "SMD pads", "pins and vias"):
    print(f"    of which {k}: {(tot['P'][k] + tot['N'][k]) / 4:.2f} pF")

# wider plane openings round the four connector pins (pad edge to plane), all four inner layers
for gap in (0.5, 1.0):
    was = 0.0555 * ER_MEAN * T_BOARD * 2.2 / (2 * 0.16)
    new = 0.0555 * ER_MEAN * T_BOARD * 2.2 / (2 * gap)
    print(f"Planes opened to {gap} mm round each T1S connector pin: {2 * (was - new):.1f} pF less per line, "
          f"about {was - new:.1f} pF less across the line (the formula is weakest here)")
# what the 1206 pads cost against 0805 pads (library C_0805_2012Metric: 1.15 x 1.45 mm)
d = (plate(1.2, 1.8) - plate(1.15, 1.45)) * FRINGE
print(f"\nC511/C512 as 0805 instead of 1206: {2 * d:.2f} pF less per line to the planes, {d:.2f} pF less across the line")
# In1 removed under C511/C512: next plane is In2's ground flood
h2 = H_OUT + cu[1][2] + di[1][2]
er2 = (H_OUT * ER_OUT + di[1][2] * di[1][3]) / (H_OUT + di[1][2])
d2 = (plate(1.2, 1.8) - plate(1.2, 1.8, h2, er2)) * FRINGE
print(f"In1 cut away under the four C511/C512 pads (next plane In2, {h2:.2f} mm down): {d2:.2f} pF less across the line")
