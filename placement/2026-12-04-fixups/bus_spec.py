#!/usr/bin/env python3
"""bus_spec.py TODAY.json OUT.json -- the In2 bundle of the 22 output-switch lines (SPI3/4/5, FLT, SNS, NTC,
SW_LHI) re-laid on even lanes: 0.55 mm pitch on the north and east runs (22 lanes), 0.36 mm on the south run
between the connector pegs and the GND ring vias (16 lanes), 0.55 mm on the run west to switch 1 (9 lanes).
Every lane keeps its order and its fan-in at U401; the vias at the lane ends slide along their own B.Cu track
onto the lane. Writes, per net, the new In2 polyline and the via moves. Plain Python (no pcbnew)."""
import json, sys, math

today = json.load(open(sys.argv[1]))
R = lambda v: round(v, 4)

# Lane order on the north/east trunk, outer (north/east) first.
K = ['/SPI3_SWITCH3_CS_L', '/SPI5_SWITCH2_CS_L', '/SPI3_SWITCH3_MOSI', '/NTC_SW2', '/SPI3_SWITCH3_MISO', '/SW_LHI',
     '/SPI4_SWITCH1_SCK', '/SPI4_SWITCH1_MISO', '/SPI5_SWITCH2_SCK', '/SPI4_SWITCH1_MOSI', '/SPI5_SWITCH2_MOSI',
     '/SPI4_SWITCH1_CS_L', '/SPI5_SWITCH2_MISO', '/SW3_FLT_L', '/SPI3_SWITCH3_SCK', '/SW3_SNS', '/NTC_SW3',
     '/SW2_SNS', '/NTC_SW1', '/SW1_SNS', '/SW1_FLT_L', '/SW2_FLT_L']
P1, P2 = 0.55, 0.36                       # trunk pitch, south-run pitch
YN0, XE0 = 48.96, 268.45                  # lane 0 on the north run (y) and the east run (x)
yN = lambda k: YN0 + P1 * k
xE = lambda k: XE0 - P1 * k
cNE = lambda k: 9.0 - P1 * (2 - math.sqrt(2)) * k          # concentric 45-degree corner
D = P1 * math.sqrt(2)                                      # x-y step between parallel 45-degree jogs

def chain(net):
    """Today's In2 route of a net, oriented from its fan-in end at U401, duplicate points dropped."""
    chs = today[net]['chains']
    if net == '/SW_LHI':                   # three chains: fan-in stub, main, west part; drop the via stub
        a, b_, c = chs[2], chs[0], chs[1]  # (198.94,55.54)->(198.20,53.45); main from (185.6,137.5); west
        pts = list(reversed(a)) + list(reversed(b_))[1:]
        pts = pts[:-1]                     # main ends (185.60,137.88)->(185.60,137.50): stop at 137.88
        pts += list(reversed(c))[1:]
    else:
        pts = chs[0]
        s = pts[0]
        if not (s[0] < 227 and s[1] < 70): pts = list(reversed(pts))
    out = []
    for p in pts:
        if not out or abs(p[0] - out[-1][0]) > 1e-6 or abs(p[1] - out[-1][1]) > 1e-6: out.append(list(p))
    return out

def trunk_entry(pts):
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        if abs(y1 - y0) < 0.015 and x1 - x0 > 0.5 and x0 >= 212 and 48.5 <= y0 <= 61: return i
    raise ValueError('no trunk entry')

LOWER_K0 = 280.7                           # x+y of SPI3_SCK's diagonal from the lower group (kept)
COL = {'/SPI5_SWITCH2_SCK': 220.8, '/SPI4_SWITCH1_MOSI': 221.0}   # keep old y past J401's via at (220.64,53.115)

def fan_in(k, net):
    pts = chain(net); h = trunk_entry(pts); W = pts[h]; V = pts[h - 1]; yn = yN(k)
    if net == '/SPI4_SWITCH1_MISO':        # north of J401's via row first, then down to the lane
        yt = 52.66
        return pts[:h] + [[V[0] + (V[1] - yt), yt], [221.0, yt], [221.0 + (yn - yt), yn]]
    if net in COL:
        X = COL[net]; d = W[1] - yn
        return pts[:h + 1] + [[X, W[1]], [X + d, yn]]
    if k >= 14:                            # lower group: re-space its diagonals 0.55 mm apart
        U = pts[h - 2]; Kk = LOWER_K0 + D * (k - 14)
        assert abs(U[1] - V[1]) < 0.015, (net, U, V)
        xh = Kk - V[1]; assert xh > U[0], (net, xh, U)
        return pts[:h - 1] + [[xh, V[1]], [Kk - yn, yn]]
    # a diagonal from the south-west meets the lane: slide the meeting point along it
    assert abs(abs(W[0] - V[0]) - abs(W[1] - V[1])) < 0.02, (net, V, W)
    J = [W[0] + (W[1] - yn), yn]; assert J[0] > V[0], (net, J, V)
    return pts[:h] + [J]

# ---- east run: switch 3 exits on their lanes, the rest shift out together in one 45-degree band ----
EXIT_E = {0: 109.125, 2: 107.625, 4: 108.35, 13: 116.2, 14: 109.7, 15: 114.5}   # y of each via's B.Cu track
CONT = [k for k in range(22) if k not in EXIT_E]                                # 16 lanes go on south
LHI_VIA_Y = 117.65
T = LHI_VIA_Y - (xE(5) - xE(1)) - D * CONT.index(5)                              # SW_LHI's jog starts at its via
# south run: 16 lanes, j = position in CONT
yS = lambda j: 138.53 - P2 * j
xL = lambda j: XE0 - P1 * j
cSE = lambda j: 5.2 - (P1 + P2 - 0.45 * math.sqrt(2)) * j     # funnel corner: diagonals 0.45 mm apart

def east_and_south(k):
    j = CONT.index(k); u = xE(k); l = xL(j); t = u - xE(1) + T + D * j
    pts = [[u, t]]
    if l > u + 1e-9: pts.append([l, t + (l - u)])
    pts += [[l, yS(j) - cSE(j)], [l - cSE(j), yS(j)]]
    return pts

def ne(k):
    return [[xE(k) - cNE(k), yN(k)], [xE(k), yN(k) + cNE(k)]]

# ---- south run west of the SE corner ----
NTC3_VIA = [228.15, 134.84]
BUMP_E = {11: 228.75, 12: 228.90, 13: 229.05, 14: 229.20, 15: 229.35}   # jog north 0.18 to pass NTC_SW3's via
BUMP_W = {11: 227.90, 12: 227.75, 13: 227.60, 14: 227.45, 15: 227.30}   # jog south 0.54 into the freed lane
ORDER_S1W = [j for j in range(16) if j != 10]                            # 15 lanes after NTC_SW3 leaves
yW = lambda i: 138.53 - P2 * i
F = lambda i: 138.53 - P1 * i                                            # fanned out for the switch-2 vias
S_FAN = 205.5
EXIT_S = {0: 190.95, 5: 190.2, 7: 192.908, 9: 191.875, 10: 189.3, 14: 186.35}   # x of each via's B.Cu track
LHI_S_VIA_X = 185.55
CONT2 = [i for i in range(15) if i not in EXIT_S]                        # 9 lanes go on west
yS2 = lambda n: 138.53 - P1 * n
S_CLOSE = {8: 185.1}
for n in range(7, -1, -1):
    du = F(CONT2[n]) - F(CONT2[n + 1])
    S_CLOSE[n] = S_CLOSE[n + 1] + (D - du)
WEST_VIA_X = {'/NTC_SW2': 153.7, '/SW_LHI': 112.75, '/SPI4_SWITCH1_SCK': 117.3, '/SPI4_SWITCH1_MISO': 119.6,
              '/SPI4_SWITCH1_MOSI': 121.15, '/SPI4_SWITCH1_CS_L': 118.625, '/SW1_SNS': 116.15, '/SW1_FLT_L': 114.25}

def south(k):
    j = CONT.index(k); pts = []
    if j == 10:                                            # NTC_SW3 ends at its via
        return [[NTC3_VIA[0] + (yS(j) - NTC3_VIA[1]), yS(j)], NTC3_VIA], ('via', NTC3_VIA)
    y = yS(j)
    if j in BUMP_E:
        b, w = BUMP_E[j], BUMP_W[j]
        pts += [[b, y], [b - 0.18, y - 0.18], [w, y - 0.18], [w - 0.54, y + 0.36]]
        i = j - 1
    else:
        i = j
    y = yW(i); s = S_FAN + 0.30 * i; d = y - F(i)
    if d > 1e-9: pts += [[s, y], [s - d, F(i)]]
    if i in EXIT_S:
        v = [EXIT_S[i], F(i)]; pts.append(v); return pts, ('via', v)
    n = CONT2.index(i); net = K[k]
    if net == '/SW_LHI': pts.append([LHI_S_VIA_X, F(i)])   # mid-lane via, moved onto the lane
    s = S_CLOSE[n]; d = yS2(n) - F(i)
    if d > 1e-9: pts += [[s, F(i)], [s - d, yS2(n)]]
    if net == '/NTC_SW1':
        old = chain(net); m = [p for p in old if abs(p[1] - 134.25) < 1e-6 and p[0] < 100][0]
        tail = old[old.index(m):]
        pts += [[113.3, yS2(n)], [113.3 - (yS2(n) - 134.25), 134.25]] + tail
        return pts, ('end', tail[-1])
    v = [WEST_VIA_X[net], yS2(n)]; pts.append(v); return pts, ('via', v)

out = {}
for k, net in enumerate(K):
    pts = fan_in(k, net) + ne(k)
    if k in EXIT_E:
        v = [xE(k), EXIT_E[k]]; pts.append(v); end = ('via', v)
    else:
        if net == '/SW_LHI': pts.append([xE(k), LHI_VIA_Y])
        pts += east_and_south(k)
        sp, end = south(k); pts += sp
    clean = []
    for p in pts:
        p = [R(p[0]), R(p[1])]
        if clean and abs(p[0] - clean[-1][0]) < 1e-4 and abs(p[1] - clean[-1][1]) < 1e-4: continue
        clean.append(p)
    # drop collinear middle points
    keep = [clean[0]]
    for a, b_, c in zip(clean, clean[1:], clean[2:]):
        if abs((b_[0] - a[0]) * (c[1] - b_[1]) - (b_[1] - a[1]) * (c[0] - b_[0])) > 1e-6: keep.append(b_)
    keep.append(clean[-1])
    for a, b_ in zip(keep, keep[1:]):
        dx, dy = abs(b_[0] - a[0]), abs(b_[1] - a[1])
        assert dx < 1e-3 or dy < 1e-3 or abs(dx - dy) < 2e-3, (net, a, b_)
    out[net] = {'lane': k, 'points': keep, 'end': end}

VIA_MOVES = [  # net, via today, via new (on the lane, along its own B.Cu track)
    ('/SPI3_SWITCH3_CS_L', (268.5, 109.2), (xE(0), 109.125)), ('/SPI3_SWITCH3_MOSI', (267.625, 107.65), (xE(2), 107.625)),
    ('/SPI3_SWITCH3_MISO', (266.35, 108.35), (xE(4), 108.35)), ('/SW3_FLT_L', (261.5, 116.2), (xE(13), 116.2)),
    ('/SPI3_SWITCH3_SCK', (261.025, 110.0), (xE(14), 109.7)), ('/SW3_SNS', (260.55, 114.45), (xE(15), 114.5)),
    ('/SW_LHI', (265.9, 118.05), (xE(5), LHI_VIA_Y)), ('/NTC_SW3', (228.15, 135.025), tuple(NTC3_VIA)),
    ('/SPI5_SWITCH2_MOSI', (192.908, 136.05), (192.908, F(7))), ('/SPI5_SWITCH2_MISO', (191.9, 135.15), (191.875, F(9))),
    ('/SPI5_SWITCH2_CS_L', (190.95, 138.75), (190.95, F(0))), ('/SPI5_SWITCH2_SCK', (190.2, 136.0), (190.2, F(5))),
    ('/SW2_SNS', (189.3, 134.7), (189.3, F(10))), ('/SW2_FLT_L', (186.3, 133.2), (186.35, F(14))),
    ('/SW_LHI', (185.6, 137.5), (LHI_S_VIA_X, F(2))),
    ('/NTC_SW2', (153.7, 138.7), (153.7, yS2(0))), ('/SW_LHI', (112.75, 138.3), (112.75, yS2(1))),
    ('/SPI4_SWITCH1_SCK', (117.3, 137.85), (117.3, yS2(2))), ('/SPI4_SWITCH1_MISO', (119.6, 137.35), (119.6, yS2(3))),
    ('/SPI4_SWITCH1_MOSI', (121.2, 135.4), (121.15, yS2(4))), ('/SPI4_SWITCH1_CS_L', (118.7, 134.8), (118.625, yS2(5))),
    ('/SW1_SNS', (116.1, 133.8), (116.15, yS2(7))), ('/SW1_FLT_L', (114.25, 132.5), (114.25, yS2(8))),
]
json.dump({'nets': out, 'via_moves': [[n, list(a), [R(b[0]), R(b[1])]] for n, a, b in VIA_MOVES]}, open(sys.argv[2], 'w'), indent=1)
for net, d in out.items(): print(f"{d['lane']:2d} {net:22s} {len(d['points']):3d} pts  end {d['end']}")
