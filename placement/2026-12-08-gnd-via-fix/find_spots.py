#!/usr/bin/env python3
"""The nearest spot for each GND via that breaks a clearance rule (user's hand edit of 2026-12-08).

    KPY find_spots.py BOARD moves.json

For each via in BAD a 0.05 mm grid round it is searched outward; a spot passes when the via there keeps, on every
copper layer, 0.75 mm from tracks and vias of the T1S_100R class (the board's T1S rule, pads exempt), 0.155 mm from
any other net's track, via or pad (0.15 mm is the 2 oz inner-layer rule; 0.105 mm from outer-layer tracks and pads
inside the ESCAPE_U401/U501 areas, where the rule is 0.1 mm), 0.205 mm from its hole to other copper and 0.255 mm
hole to hole. Pours are left to the refill; DRC is the judge afterwards (apply_moves.py, build.sh).
"""
import json, math, os, sys
import pcbnew
F, T = pcbnew.FromMM, pcbnew.ToMM
BAD = [(154.5, 44.85), (155.6, 44.85), (153.1, 50.3), (156.8, 50.1), (161.1, 58.35), (166.0, 37.15), (194.9, 56.55), (202.35, 54.5)]
# M: margin over each rule. A via with no spot at the defaults is searched again finer and tighter:
#   ONLY=194.9,56.55 M=0.0005 STEP=0.005 RMAX=0.4 KPY find_spots.py BOARD moves_fine.json
M = float(os.environ.get("M", 0.005)); RMAX = float(os.environ.get("RMAX", 1.5)); STEP = float(os.environ.get("STEP", 0.025))
if os.environ.get("ONLY"): BAD = [tuple(float(q) for q in os.environ["ONLY"].split(","))]
b = pcbnew.LoadBoard(sys.argv[1])
cu = [l for l in b.GetEnabledLayers().CuStack()]
t1s = lambda it: it.GetNetClassName() == "T1S_100R"

def seg_d(px, py, x0, y0, x1, y1):
    dx, dy = x1 - x0, y1 - y0; L2 = dx * dx + dy * dy
    u = 0 if L2 == 0 else max(0, min(1, ((px - x0) * dx + (py - y0) * dy) / L2))
    return math.hypot(px - x0 - u * dx, py - y0 - u * dy)

ESC = [z.GetBoundingBox() for z in b.Zones() if z.GetIsRuleArea() and z.GetZoneName().startswith("ESCAPE_")]
OUTER = (pcbnew.F_Cu, pcbnew.B_Cu)

def ok(v, x, y, near=None):
    pad, drill = T(v.GetWidth(pcbnew.F_Cu)), T(v.GetDrill())
    reach = 0.75 + pad / 2 + 1.0
    esc = any(e.Contains(pcbnew.VECTOR2I(F(x), F(y))) for e in ESC)
    for t in (near if near is not None else b.GetTracks()):
        if t.m_Uuid == v.m_Uuid: continue
        if t.Type() == pcbnew.PCB_VIA_T:
            tx, ty = T(t.GetPosition().x), T(t.GetPosition().y)
            if abs(tx - x) > reach or abs(ty - y) > reach: continue
            d = math.hypot(tx - x, ty - y); tp, td = T(t.GetWidth(pcbnew.F_Cu)), T(t.GetDrill())
            if d - drill / 2 - td / 2 < (0.25 + M): return False                                  # hole to hole, own net too
            if t.GetNetCode() == v.GetNetCode(): continue
            if d - pad / 2 - tp / 2 < (0.75 if t1s(t) else (0.15 + M)): return False
            if d - drill / 2 - tp / 2 < (0.20 + M): return False
        else:
            if t.GetNetCode() == v.GetNetCode(): continue
            x0, y0, x1, y1 = T(t.GetStart().x), T(t.GetStart().y), T(t.GetEnd().x), T(t.GetEnd().y)
            if min(x0, x1) - reach > x or max(x0, x1) + reach < x or min(y0, y1) - reach > y or max(y0, y1) + reach < y: continue
            d = seg_d(x, y, x0, y0, x1, y1) - T(t.GetWidth()) / 2
            if d - pad / 2 < (0.75 if t1s(t) else (0.10 + M) if esc and t.GetLayer() in OUTER else (0.15 + M)) or d - drill / 2 < (0.20 + M): return False
    probe = pcbnew.SHAPE_CIRCLE(pcbnew.VECTOR2I(F(x), F(y)), F(pad / 2))
    hole = pcbnew.SHAPE_CIRCLE(pcbnew.VECTOR2I(F(x), F(y)), F(drill / 2))
    for fp in b.GetFootprints():
        if not fp.GetBoundingBox().Contains(pcbnew.VECTOR2I(F(x), F(y))) and not fp.GetBoundingBox().GetInflated(F(1.5)).Contains(pcbnew.VECTOR2I(F(x), F(y))): continue
        bga = fp.GetPadCount() > 100                # no via on or against a ball, a GND ball either (F11: no vias on U401's balls)
        for p in fp.Pads():
            for l in cu:
                if not p.IsOnLayer(l): continue
                sh = p.GetEffectiveShape(l)
                if (bga or p.GetNetCode() != v.GetNetCode()) and (sh.Collide(probe, F((0.10 + M) if esc and l in OUTER else (0.15 + M))) or sh.Collide(hole, F((0.20 + M)))): return False
                if p.GetNetCode() == v.GetNetCode() and p.HasHole() and sh.Collide(hole, F((0.25 + M))): return False
    for z in b.Zones():                                                                     # no vias in keep-outs
        if z.GetIsRuleArea() and z.GetDoNotAllowVias() and z.Outline().Collide(probe): return False
    return True

out = []
for bx, by in BAD:
    v = next(t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and abs(T(t.GetPosition().x) - bx) < 1e-3 and abs(T(t.GetPosition().y) - by) < 1e-3)
    ends = [t.GetNetname() for t in b.GetTracks() if t.Type() != pcbnew.PCB_VIA_T and (t.GetStart() == v.GetPosition() or t.GetEnd() == v.GetPosition())]
    n = int(RMAX / STEP)
    cands = sorted(((math.hypot(i * STEP, j * STEP), i * STEP, j * STEP) for i in range(-n, n + 1) for j in range(-n, n + 1) if 0 < math.hypot(i * STEP, j * STEP) <= RMAX))
    box = v.GetBoundingBox().GetInflated(F(RMAX + 2.0))
    near = [t for t in b.GetTracks() if t.GetBoundingBox().Intersects(box)]
    spot = next(((round(bx + dx, 4), round(by + dy, 4), round(d, 3)) for d, dx, dy in cands if ok(v, bx + dx, by + dy, near)), None)
    out.append({"from": [bx, by], "to": list(spot[:2]) if spot else None, "moved_mm": spot[2] if spot else None,
                "pad": T(v.GetWidth(pcbnew.F_Cu)), "drill": T(v.GetDrill()), "tracks_ending_on_it": ends, "passes_where_it_is": ok(v, bx, by)})
    print(out[-1])
json.dump(out, open(sys.argv[2], "w"), indent=1)
