#!/usr/bin/env python3
"""Layout facts for the four NTCs (GATE-TMP-01): where each sits against the part it measures, what copper its
pads share with that part, how close battery-potential copper comes to its sense net, and how its line runs to
the MCU.

    KPY ntc_layout.py BOARD.kicad_pcb [OUT.json]       (run from the repo root)
"""
import json, math, sys
sys.path.insert(0, "placement/2026-11-02-bars/rmii")
import pcbnew
import rmii_timing as R
T, F = pcbnew.ToMM, pcbnew.FromMM
b = pcbnew.LoadBoard(sys.argv[1])
SENS = {"RT201": ("R201", "R212", "C216", "C1"), "RT601": ("U601", "R607", "C607", "E4"),
        "RT701": ("U701", "R707", "C707", "F9"), "RT801": ("U801", "R807", "C807", "B9")}
HOT = lambda n: any(k in n for k in ("VBAT", "/OUT", "RS_SENSE")) and "MON" not in n
cu = list(b.GetEnabledLayers().CuStack())
def fab_box(f):
    lay = pcbnew.B_Fab if f.GetLayer() == pcbnew.B_Cu else pcbnew.F_Fab
    xs, ys = [], []
    for g in f.GraphicalItems():
        if g.GetLayer() == lay and g.Type() == pcbnew.PCB_SHAPE_T:
            q = g.GetBoundingBox(); xs += [T(q.GetLeft()), T(q.GetRight())]; ys += [T(q.GetTop()), T(q.GetBottom())]
    return (min(xs), min(ys), max(xs), max(ys)) if xs else None
def box_gap(a, c):
    dx = max(a[0] - c[2], c[0] - a[2], 0); dy = max(a[1] - c[3], c[1] - a[3], 0); return math.hypot(dx, dy)
out = {}
for rt, (hot, rpu, cf, ball) in SENS.items():
    f, h = b.FindFootprintByReference(rt), b.FindFootprintByReference(hot)
    pads = {p.GetNumber(): p for p in f.Pads()}; sense = pads["1"].GetNetname(); gnd = pads["2"].GetNetname()
    lay = f.GetLayer()
    print(f"{rt} ({sense}) at ({T(f.GetPosition().x):.2f}, {T(f.GetPosition().y):.2f}) {b.GetLayerName(lay)} rot {f.GetOrientationDegrees():.0f}; measures {hot} at ({T(h.GetPosition().x):.2f}, {T(h.GetPosition().y):.2f}) {b.GetLayerName(h.GetLayer())}")
    g = box_gap(fab_box(f), fab_box(h)); print(f"   body to body: {g:.2f} mm (fab outlines)")
    # nearest pad of the hot part, and its net
    best = min(((math.hypot(T(p.GetPosition().x - f.GetPosition().x), T(p.GetPosition().y - f.GetPosition().y)), p.GetNumber(), p.GetNetname(), T(p.GetSize().x) * T(p.GetSize().y)) for p in h.Pads()), key=lambda t: t[0])
    big = max(h.Pads(), key=lambda p: p.GetSize().x * p.GetSize().y)
    print(f"   nearest pad of {hot}: pad {best[1]} ({best[2]}) {best[0]:.2f} mm centre to centre; its largest pad {big.GetNumber()} ({big.GetNetname()}) is {math.hypot(T(big.GetPosition().x - f.GetPosition().x), T(big.GetPosition().y - f.GetPosition().y)):.2f} mm away")
    # copper each NTC pad stands in: pours touching the pad
    for num, p in pads.items():
        zs = [f"{z.GetZoneName()} [{z.GetNetname()}]" for z in b.Zones() if not z.GetIsRuleArea() and z.IsOnLayer(lay) and z.GetNetCode() == p.GetNetCode() and z.GetFilledPolysList(lay).Collide(p.GetEffectiveShape(lay), F(0.01))]
        vs = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and t.GetNetCode() == p.GetNetCode() and math.hypot(T(t.GetPosition().x - p.GetPosition().x), T(t.GetPosition().y - p.GetPosition().y)) < 1.5]
        print(f"   pad {num} [{p.GetNetname()}]: pour on its layer {zs or 'none'}; vias within 1.5 mm: {len(vs)}")
    # clearance from the sense net's copper to battery-potential copper, per layer
    mine = [t for t in b.GetTracks() if t.GetNetname() == sense] + [p for fp in b.GetFootprints() for p in fp.Pads() if p.GetNetname() == sense]
    worst = (1e9, None)
    for l in cu:
        ms = [(m, m.GetEffectiveShape(l)) for m in mine if m.IsOnLayer(l)]
        if not ms: continue
        others = [(t.GetNetname(), t.GetEffectiveShape(l)) for t in b.GetTracks() if HOT(t.GetNetname()) and t.IsOnLayer(l)]
        others += [(p.GetNetname(), p.GetEffectiveShape(l)) for fp in b.GetFootprints() for p in fp.Pads() if HOT(p.GetNetname()) and p.IsOnLayer(l)]
        zones = [(z.GetNetname(), z.GetFilledPolysList(l)) for z in b.Zones() if not z.GetIsRuleArea() and z.IsOnLayer(l) and HOT(z.GetNetname())]
        for m, sh in ms:
            bbm = m.GetBoundingBox().GetInflated(F(3))
            for n, osh in others:
                if not osh.BBox().Intersects(bbm): continue
                lo, hi = 0.0, 3.0
                if not sh.Collide(osh, F(hi)): continue
                for _ in range(12):
                    mid = (lo + hi) / 2
                    if sh.Collide(osh, F(mid)): hi = mid
                    else: lo = mid
                if hi < worst[0]: worst = (hi, f"{n} on {b.GetLayerName(l)}")
            for n, poly in zones:
                if not poly.BBox().Intersects(bbm): continue
                lo, hi = 0.0, 3.0
                if not poly.Collide(sh, F(hi)): continue
                for _ in range(12):
                    mid = (lo + hi) / 2
                    if poly.Collide(sh, F(mid)): hi = mid
                    else: lo = mid
                if hi < worst[0]: worst = (hi, f"{n} pour on {b.GetLayerName(l)}")
    print(f"   sense net to battery-potential copper: {'over 3 mm everywhere' if worst[1] is None else f'{worst[0]:.2f} mm at closest ({worst[1]})'}")
    # the line to the MCU
    pth = R.path(b, sense, pads["1"], R.pad(b, "U401", ball))
    pr, pc = b.FindFootprintByReference(rpu), b.FindFootprintByReference(cf)
    u = R.pad(b, "U401", ball)
    d = lambda fp: math.hypot(T(fp.GetPosition().x - u.GetPosition().x), T(fp.GetPosition().y - u.GetPosition().y))
    print(f"   line to U401 {ball}: {pth['mm']} mm, vias {pth['vias']}, {pth['layers']}; pull-up {rpu} {d(pr):.1f} mm and filter {cf} {d(pc):.1f} mm from the ball")
    out[rt] = dict(sense=sense, hot=hot, body_gap_mm=round(g, 2), hot_clear_mm=None if worst[1] is None else round(worst[0], 2), hot_clear_at=worst[1], line=pth, pullup_mm=round(d(pr), 1), filter_mm=round(d(pc), 1))
if len(sys.argv) > 2: json.dump(out, open(sys.argv[2], "w"), indent=1)
