#!/usr/bin/env python3
"""out_r.py BOARD [OUTn ...] -- for each output, its copper from the switch's OUT pins to the connector's pin 1 on
F.Cu, In2 and B.Cu (the only layers with OUT copper), solved as copper_r.py does (0.2 mm cells, 85 C, 18 um via
plating; a via barrel joins F-In2 over 0.79 mm and In2-B over 1.21 mm of the 2.0 mm board; the THT pin joins its
layers). At 10 A: resistance, loss, each layer's share of the current where it leaves the switch end, and each
via's current. KiCad's Python (numpy, scipy)."""
import sys, math, glob, os, json, pcbnew
try:
    import numpy as np; from scipy.sparse import lil_matrix; from scipy.sparse.linalg import spsolve
except ImportError:
    sys.path += glob.glob(os.path.expanduser("~/.cache/dropout/krt-venv/lib/python3*/site-packages"))
    import numpy as np; from scipy.sparse import lil_matrix; from scipy.sparse.linalg import spsolve
F, M = pcbnew.FromMM, pcbnew.ToMM
SW = {1: ('U601', '9,10,11', 'J904'), 2: ('U601', '6,7,8', 'J905'), 3: ('U701', '9,10,11', 'J906'),
      4: ('U701', '6,7,8', 'J907'), 5: ('U801', '9,10,11', 'J908'), 6: ('U801', '6,7,8', 'J909')}
LAYERS = ['F.Cu', 'In2.Cu', 'B.Cu']; Z = {'F.Cu': 0.0, 'In2.Cu': 0.79, 'B.Cu': 2.0}
TK = {'F.Cu': 35e-6, 'In2.Cu': 70e-6, 'B.Cu': 35e-6}     # 1 oz outer, 2 oz inner (DEC-027)
rho = 1.72e-8 * (1 + 0.00393 * 65); h = 0.2; AMPS = 10.0
board = sys.argv[1]; want = [int(s.replace('OUT', '')) for s in sys.argv[2:]] or list(range(1, 7))
b = pcbnew.LoadBoard(board); lid = {L: b.GetLayerID(L) for L in LAYERS}
res = {}
for k in want:
    net = f'/OUT{k}'; ref, nums, jref = SW[k]; nc = b.FindNet(net).GetNetCode()
    polys = {L: [z.GetFilledPolysList(lid[L]) for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetCode() == nc and z.IsOnLayer(lid[L])] for L in LAYERS}
    npads = [p for fp in b.GetFootprints() for p in fp.Pads() if p.GetNetCode() == nc]
    vias = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and t.GetNetCode() == nc]
    boxes = [ps.BBox() for L in LAYERS for ps in polys[L]] + [p.GetBoundingBox() for p in npads]
    x0, y0 = min(M(r.GetLeft()) for r in boxes), min(M(r.GetTop()) for r in boxes)
    x1, y1 = max(M(r.GetRight()) for r in boxes), max(M(r.GetBottom()) for r in boxes)
    nx, ny = int((x1 - x0) / h) + 1, int((y1 - y0) / h) + 1
    tcells = set()
    for t in b.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T or t.GetNetCode() != nc: continue
        for li, L in enumerate(LAYERS):
            if not t.IsOnLayer(lid[L]): continue
            ax, ay, bx, by = M(t.GetStart().x), M(t.GetStart().y), M(t.GetEnd().x), M(t.GetEnd().y)
            w = M(t.GetWidth()); n_ = max(1, int(math.hypot(bx - ax, by - ay) / (h / 3)))
            for s_ in range(n_ + 1):
                xc, yc = ax + (bx - ax) * s_ / n_, ay + (by - ay) * s_ / n_
                r_ = max(0, int(w / 2 / h))
                for di in range(-r_, r_ + 1):
                    for dj in range(-r_, r_ + 1): tcells.add((li, int((xc - x0) / h) + di, int((yc - y0) / h) + dj))
    idx = {}
    for li, L in enumerate(LAYERS):
        for i in range(nx):
            for j in range(ny):
                pt = pcbnew.VECTOR2I(F(x0 + (i + .5) * h), F(y0 + (j + .5) * h))
                on = any(ps.Contains(pt) for ps in polys[L]) or any(p.IsOnLayer(lid[L]) and p.HitTest(pt) for p in npads if abs(M(p.GetPosition().x) - M(pt.x)) < 5 and abs(M(p.GetPosition().y) - M(pt.y)) < 5)
                if on or (li, i, j) in tcells: idx[(li, i, j)] = len(idx)
    n = len(idx); G = lil_matrix((n, n)); I = np.zeros(n)
    def link(a_, c_, g):
        G[a_, a_] += g; G[c_, c_] += g; G[a_, c_] -= g; G[c_, a_] -= g
    for (li, i, j), q in idx.items():
        g = TK[LAYERS[li]] / rho
        for di, dj in ((1, 0), (0, 1)):
            m = idx.get((li, i + di, j + dj))
            if m is not None: link(q, m, g)
    vlinks = []
    for v in vias:
        i, j = int((M(v.GetPosition().x) - x0) / h), int((M(v.GetPosition().y) - y0) / h)
        d = M(v.GetDrillValue()) * 1e-3
        ks = [(L, idx.get((li, i, j))) for li, L in enumerate(LAYERS)]; ks = [(L, q) for L, q in ks if q is not None]
        segs = []
        for (La, qa), (Lb, qb) in zip(ks, ks[1:]):
            g = math.pi * d * 18e-6 / (rho * (Z[Lb] - Z[La]) * 1e-3); link(qa, qb, g); segs.append((qa, qb, g))
        vlinks.append((v, segs))
    for p in npads:
        if p.HasHole():
            i, j = int((M(p.GetPosition().x) - x0) / h), int((M(p.GetPosition().y) - y0) / h)
            ks = [idx.get((li, i, j)) for li in range(3)]; ks = [q for q in ks if q is not None]
            for qa, qb in zip(ks, ks[1:]): link(qa, qb, 1e3)
    def cells(ps):
        return sorted({q for p in ps for (li, i, j), q in idx.items() if p.IsOnLayer(lid[LAYERS[li]]) and p.HitTest(pcbnew.VECTOR2I(F(x0 + (i + .5) * h), F(y0 + (j + .5) * h)))})
    src = cells([p for p in b.FindFootprintByReference(ref).Pads() if p.GetNumber() in nums.split(',')])
    snk = cells([p for p in b.FindFootprintByReference(jref).Pads() if p.GetNumber() == '1'])
    for q in range(n): G[q, q] += 1e-6
    for q in src: G[q, :] = 0; G[q, q] = 1; I[q] = 0
    for q in snk: I[q] -= AMPS / len(snk)
    V = spsolve(G.tocsr(), I); R = -float(np.mean([V[q] for q in snk])) / AMPS
    vi = sorted((abs(sum((V[qa] - V[qb]) * g for qa, qb, g in segs[:1])), M(v.GetPosition().x), M(v.GetPosition().y)) for v, segs in vlinks if segs)
    # per-via current: the larger of its two barrel sections (F-In2, In2-B)
    vmax = sorted(((max(abs((V[qa] - V[qb]) * g) for qa, qb, g in segs), round(M(v.GetPosition().x), 2), round(M(v.GetPosition().y), 2)) for v, segs in vlinks if segs), reverse=True)
    vmax = [(float(a), x, y) for a, x, y in vmax]
    res[k] = {'R_mohm': float(R * 1e3), 'loss_W': float(R * AMPS ** 2), 'vias': len(vias), 'via_A_max': vmax[0][0] if vmax else 0,
              'via_A_top': vmax[:5], 'n_over_1A': sum(a > 1 for a, _, _ in vmax), 'n_under_0.1A': sum(a < 0.1 for a, _, _ in vmax)}
    print(f"OUT{k}: {R*1e3:.3f} mohm, {R*AMPS**2:.3f} W at 10 A; {len(vias)} vias, busiest {vmax[0][0]:.2f} A at {vmax[0][1:]}, "
          f"{res[k]['n_over_1A']} over 1 A, {res[k]['n_under_0.1A']} under 0.1 A; top {[(round(a,2),x,y) for a,x,y in vmax[:4]]}")
if os.environ.get("OUTJSON"): json.dump(res, open(os.environ.get('OUTJSON', '/dev/null'), 'w'), indent=1)
