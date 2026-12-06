#!/usr/bin/env python3
"""lanes_spec.py OUTDIR -- F16: the lanes of two In2 bundles, as explicit edits for lanes_apply.py.

Area A, the RMII/MDIO bundle U501 -> U401 along the north edge (11 lanes): 0.6 mm pitch on the long run
from 3V3_MAIN_PG's y 31.95 (the peg of J903 at (174.5, 40) bounds the last lane), a concentric corner
into U401 with 0.6 mm verticals, the three RX end vias on the corner's diagonals, every end via slid
along its own B.Cu track. The TX lines keep their path under U501; their dip under the RX vias is
re-spaced to 0.55 mm (between T1S_IRQ_L's via above and a 3V3_MAIN via at
(165.525, 41.33) below), with 45 deg rises 0.6 mm apart up to the run. One GND via moves south to make room.

Area B, the diagonal bundle south-west of U401 (11 lanes): one even pitch between I2C0_SDA (held by the
GND via at (192.375, 52.185)) and TMP175_ALERT_L, a concentric turn into the south tails at the same
pitch, every tail via slid along its own B.Cu track (they all run west on B.Cu).

Ops: path (replace the In2 path of a net between two of its vertices by a polyline), via (move),
bdel (delete a B.Cu track by its ends), bmove (move one end of a B.Cu track)."""
import json, math, sys, os

R2 = math.sqrt(2)
r = lambda v: round(v, 4)
P = lambda x, y: [r(x), r(y)]


def check45(net, pts):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        assert dx < 1e-3 or dy < 1e-3 or abs(dx - dy) < 2e-3, (net, (x0, y0), (x1, y1))
        assert dx + dy > 1e-4, (net, 'zero segment', (x0, y0))


def area_a():
    ops = []
    p = 0.6
    Y = lambda k: 31.95 + p * k                    # run lanes, k = 0 (3V3_MAIN_PG, unchanged) .. 10
    D0 = 189.091 - 31.95                             # PG's corner diagonal x - y
    D = lambda k: D0 - p * R2 * k
    X0 = 193.9
    Xv = lambda k: X0 - p * k                       # corner verticals

    def corner(k, end):                             # from the run into the corner: [turn, diag end, (vertical end)]
        y = Y(k)
        if end[0] == 'vert':
            x = Xv(k)
            return [P(D(k) + y, y), P(x, x - D(k)), P(x, end[1])]
        return [P(D(k) + y, y), P(D(k) + end[1], end[1])]       # via on the diagonal at y = end[1]

    def entry(via, k):                              # NE diagonal from a west via up to the run (x + y = const)
        s = via[0] + via[1]
        return [P(*via), P(s - Y(k), Y(k))]

    def path(net, a, b, pts):
        check45(net, pts); ops.append({'op': 'path', 'net': net, 'a': a, 'b': b, 'points': pts})

    # MDC (k1): via (154.9, 34.15) -> run -> vertical at 193.3 -> via moves onto its B.Cu diagonal
    pts = entry((154.9, 34.15), 1) + corner(1, ('vert', 46.95))
    path('/MDIO0_T1S_MDC', [154.9, 34.15], [191.85, 46.725], pts)
    ops += [{'op': 'via', 'net': '/MDIO0_T1S_MDC', 'from': [191.85, 46.725], 'to': pts[-1]},
            {'op': 'bdel', 'net': '/MDIO0_T1S_MDC', 'a': [191.85, 46.725], 'b': [193.075, 46.725]},
            {'op': 'bmove', 'net': '/MDIO0_T1S_MDC', 'a': [193.075, 46.725], 'b': [194.25, 47.9], 'to': pts[-1]}]
    assert abs((pts[-1][0] - pts[-1][1]) - (193.075 - 46.725)) < 1e-3       # on the B.Cu diagonal
    # MDIO (k2)
    pts = entry((158.25, 34.2), 2) + corner(2, ('vert', 46.35))
    path('/MDIO0_T1S_MDIO', [158.25, 34.2], [191.15, 46.35], pts)
    ops += [{'op': 'via', 'net': '/MDIO0_T1S_MDIO', 'from': [191.15, 46.35], 'to': pts[-1]},
            {'op': 'bmove', 'net': '/MDIO0_T1S_MDIO', 'a': [191.15, 46.35], 'b': [193.4, 46.35], 'to': pts[-1]}]
    # RXD0 (k3): via (160.9, 34.655) jogs up to the run; ends on its corner diagonal at y 34.6
    v = (160.9, 34.655); y3 = Y(3)
    pts = [P(*v), P(v[0] + (v[1] - y3), y3)] + corner(3, ('via', 34.6))
    path('/RMII0_T1S_RXD0', [160.9, 34.655], [189.2, 34.6], pts)
    ops += [{'op': 'via', 'net': '/RMII0_T1S_RXD0', 'from': [189.2, 34.6], 'to': pts[-1]},
            {'op': 'bmove', 'net': '/RMII0_T1S_RXD0', 'a': [189.2, 34.6], 'b': [191.65, 34.6], 'to': pts[-1]}]
    # RXD1 (k4), CRS_DV (k5), RX_ER (k6), T1S_IRQ_L (k7): diagonal entries from their vias, kept
    pts = entry((161.675, 37.67), 4) + corner(4, ('via', 35.15))
    path('/RMII0_T1S_RXD1', [161.675, 37.67], [190.1, 35.15], pts)
    ops += [{'op': 'via', 'net': '/RMII0_T1S_RXD1', 'from': [190.1, 35.15], 'to': pts[-1]},
            {'op': 'bmove', 'net': '/RMII0_T1S_RXD1', 'a': [190.1, 35.15], 'b': [190.95, 35.15], 'to': pts[-1]}]
    pts = entry((162.775, 38.205), 5) + corner(5, ('vert', 43.05))
    path('/RMII0_T1S_CRS_DV', [162.775, 38.205], [190.6, 43.05], pts)
    ops += [{'op': 'via', 'net': '/RMII0_T1S_CRS_DV', 'from': [190.6, 43.05], 'to': pts[-1]},
            {'op': 'bmove', 'net': '/RMII0_T1S_CRS_DV', 'a': [190.6, 43.05], 'b': [191.8, 43.05], 'to': pts[-1]}]
    pts = entry((163.875, 38.655), 6) + corner(6, ('via', 36.7))
    path('/RMII0_T1S_RX_ER', [163.875, 38.655], [189.55, 36.7], pts)
    ops += [{'op': 'via', 'net': '/RMII0_T1S_RX_ER', 'from': [189.55, 36.7], 'to': pts[-1]},
            {'op': 'bmove', 'net': '/RMII0_T1S_RX_ER', 'a': [189.55, 36.7], 'b': [191.5, 36.7], 'to': pts[-1]}]
    pts = entry((164.955, 39.25), 7) + corner(7, ('vert', 45.75))
    path('/T1S_IRQ_L', [164.955, 39.25], [190.15, 45.8], pts)
    ops += [{'op': 'via', 'net': '/T1S_IRQ_L', 'from': [190.15, 45.8], 'to': pts[-1]},
            {'op': 'bdel', 'net': '/T1S_IRQ_L', 'a': [190.15, 45.8], 'b': [190.2, 45.75]},
            {'op': 'bmove', 'net': '/T1S_IRQ_L', 'a': [190.2, 45.75], 'b': [193.1, 45.75], 'to': pts[-1]}]
    # TX lines (k8-10): unchanged under U501 and down to the dip; dip at 0.6 mm; parallel rising band
    S8 = 206.75
    tx = [('/RMII0_T1S_TX_EN', (151.28, 37.75), (159.1832, 37.75), 39.75, (188.2, 43.6), (188.2, 43.7), 43.7,
           [191.75, 43.7]),
          ('/RMII0_T1S_TXD0', (152.2568, 38.2568), (158.9568, 38.2568), 40.30, (187.5, 44.1), (187.5, 44.1), 44.1,
           [192.25, 44.1]),
          ('/RMII0_T1S_TXD1', (152.3283, 38.8525), (158.7025, 38.8525), 40.85, (186.95, 44.6), (186.95, 44.6), 44.6,
           [192.2, 44.6])]
    for j, (net, via, knee, ydip, oldend, oldvia, yv, bfar) in enumerate(tx):
        k = 8 + j; S = S8 + p * R2 * j; c = knee[0] - knee[1]
        pts = [P(*via), P(*knee), P(c + ydip, ydip), P(S - ydip, ydip), P(S - Y(k), Y(k))] + corner(k, ('vert', yv))
        path(net, list(via), list(oldend), pts)
        ops += [{'op': 'via', 'net': net, 'from': list(oldvia), 'to': pts[-1]},
                {'op': 'bmove', 'net': net, 'a': list(oldvia), 'b': bfar, 'to': pts[-1]}]
    # GND return via between the old TXD0 and TXD1 dips: south, between the new TXD1 dip and T1S_REFCLK
    ops.append({'op': 'via', 'net': 'GND', 'from': [166.575, 40.705], 'to': [166.575, 41.47]})
    return ops


def area_b():
    ops = []
    C2, C10 = 192.85 + 52.35, 194.175 + 57.925      # I2C0_SDA and TMP175_ALERT_L diagonals (x + y), kept
    q = (C10 - C2) / 8
    C = lambda k: C2 + q * (k - 2)
    pv = q / R2                                     # perpendicular pitch, also the tails' x pitch
    X = lambda k: 181.3 + pv * (k - 2)              # tails; I2C0_SDA's stays at 181.3

    def path(net, a, b, pts):
        check45(net, pts); ops.append({'op': 'path', 'net': net, 'a': a, 'b': b, 'points': pts})

    def tail(k, yv):
        return [P(X(k), C(k) - X(k)), P(X(k), yv)]

    # I2C0_SCL (k3): its vertical moves 0.3 mm east to 193.45 (0.6 mm from SDA's)
    s0 = 194.3843 + 49.39
    pts = [P(194.3843, 49.39), P(193.45, s0 - 193.45), P(193.45, C(3) - 193.45)] + tail(3, 68.4)
    path('/I2C0_TELEMETRY_SCL', [194.3843, 49.39], [182.2, 68.4], pts)
    ops += [{'op': 'via', 'net': '/I2C0_TELEMETRY_SCL', 'from': [182.2, 68.4], 'to': pts[-1]},
            {'op': 'bmove', 'net': '/I2C0_TELEMETRY_SCL', 'a': [182.2, 68.4], 'b': [171.125, 68.4], 'to': pts[-1]}]
    # I2C1_SDA (k4): horizontal from the east at y 54.65
    pts = [P(196.2032, 54.65), P(C(4) - 54.65, 54.65)] + tail(4, 65.75)
    path('/I2C1_TEMP_SDA', [196.2032, 54.65], [183.0, 65.625], pts)
    ops += [{'op': 'via', 'net': '/I2C1_TEMP_SDA', 'from': [183.0, 65.625], 'to': pts[-1]},
            {'op': 'bdel', 'net': '/I2C1_TEMP_SDA', 'a': [182.875, 65.75], 'b': [183.0, 65.625]},
            {'op': 'bmove', 'net': '/I2C1_TEMP_SDA', 'a': [182.875, 65.75], 'b': [149.65, 65.75], 'to': pts[-1]}]
    # I2C1_SCL (k5)
    pts = [P(196.0148, 55.1148), P(C(5) - 55.1148, 55.1148)] + tail(5, 65.15)
    path('/I2C1_TEMP_SCL', [196.0148, 55.1148], [184.05, 65.15], pts)
    ops += [{'op': 'via', 'net': '/I2C1_TEMP_SCL', 'from': [184.05, 65.15], 'to': pts[-1]},
            {'op': 'bdel', 'net': '/I2C1_TEMP_SCL', 'a': [184.05, 65.15], 'b': [184.1, 65.2]},
            {'op': 'bmove', 'net': '/I2C1_TEMP_SCL', 'a': [184.05, 65.15], 'b': [171.225, 65.15], 'to': pts[-1]}]
    # LM_FLT_L (k6)
    pts = [P(195.7148, 55.4648), P(C(6) - 55.4648, 55.4648)] + tail(6, 66.9)
    path('/LM_FLT_L', [195.7148, 55.4648], [183.95, 66.75], pts)
    ops += [{'op': 'via', 'net': '/LM_FLT_L', 'from': [183.95, 66.75], 'to': pts[-1]},
            {'op': 'bdel', 'net': '/LM_FLT_L', 'a': [183.8, 66.9], 'b': [183.95, 66.75]},
            {'op': 'bmove', 'net': '/LM_FLT_L', 'a': [183.8, 66.9], 'b': [158.05, 66.9], 'to': pts[-1]}]
    # INA228_ALERT_L (k7)
    pts = [P(195.8968, 56.225), P(C(7) - 56.225, 56.225)] + tail(7, 67.425)
    path('/INA228_ALERT_L', [195.8968, 56.225], [184.45, 67.45], pts)
    ops += [{'op': 'via', 'net': '/INA228_ALERT_L', 'from': [184.45, 67.45], 'to': pts[-1]},
            {'op': 'bdel', 'net': '/INA228_ALERT_L', 'a': [184.425, 67.425], 'b': [184.45, 67.45]},
            {'op': 'bmove', 'net': '/INA228_ALERT_L', 'a': [184.425, 67.425], 'b': [181.532, 67.425], 'to': pts[-1]}]
    # NTC_RSENSE (k8): from its via (193.75, 56.7) by a short step onto the lane; tail down to the test via kept
    tv = (185.2, 69.2625); xt = X(8)
    pts = [P(193.75, 56.7), P(C(8) - 56.7, 56.7), P(xt, C(8) - xt), P(xt, tv[1] - (tv[0] - xt)), P(*tv)]
    path('/NTC_RSENSE', [193.75, 56.7], [185.2, 69.2625], pts)
    # BATT_MON (k9): the same from its via (193.85, 57.5)
    pts = [P(193.85, 57.5), P(C(9) - 57.5, 57.5)] + tail(9, 66.275)
    path('/BATT_MON', [193.85, 57.5], [185.6, 66.25], pts)
    ops += [{'op': 'via', 'net': '/BATT_MON', 'from': [185.6, 66.25], 'to': pts[-1]},
            {'op': 'bdel', 'net': '/BATT_MON', 'a': [185.6, 66.25], 'b': [185.25, 66.25]},
            {'op': 'bdel', 'net': '/BATT_MON', 'a': [185.25, 66.25], 'b': [185.225, 66.275]},
            {'op': 'bmove', 'net': '/BATT_MON', 'a': [185.225, 66.275], 'b': [149.925, 66.275], 'to': pts[-1]}]
    return ops


def area_c():
    """F17: the F15 fan-in south of U401, lanes k8 (SPI5_SWITCH2_SCK) to k21 (SW2_FLT_L) of the output-switch bundle.
    Horizontals at 0.55 mm from y 61.125 (the window between the SW3_FLT_L and SW3_SNS vias, whose B.Cu tracks run
    west and fix their y); the lower group's diagonals (k14-21, x + y kept from F15) and the middle group's (k10-13,
    which thread J401's escape vias with a 1.55 mm vertical each) are concentric at 0.55 mm; the five drops from
    U401 turn concentrically into their horizontals, all but SW2_FLT_L north-east of the 3V3_MAIN via at
    (200.275, 65.38). Vias stay, except NTC_SW3's, which slides along its B.Cu diagonal onto its lane."""
    ops = []
    p = 0.55
    yh = lambda k: 61.125 + p * (k - 8)
    D = p * R2

    def path(net, a, b, pts):
        check45(net, pts); ops.append({'op': 'path', 'net': net, 'a': a, 'b': b, 'points': pts})

    # k8, k9: keep their diagonals (x + y) up through J401's vias; only the horizontal moves
    y = yh(8); path('/SPI5_SWITCH2_SCK', [207.975, 61.005], [215.49, 57.66],
                    [P(207.975, 61.005), P(207.975 + (y - 61.005), y), P(273.15 - y, y), P(215.49, 57.66)])
    y = yh(9); path('/SPI4_SWITCH1_MOSI', [206.975, 61.005], [220.15, 54.05],
                    [P(206.975, 61.005), P(206.975, y - 0.275), P(207.25, y), P(274.2 - y, y), P(220.15, 54.05)])
    # k10-13: lower diagonal -> vertical between J401's via columns -> upper diagonal -> north-run lane
    yN = lambda k: 48.96 + p * k
    KL = {10: 276.75}; KU = {10: 275.2}
    for k in (11, 12, 13):
        KL[k] = KL[10] + D * (k - 10); KU[k] = KU[10] + D * (k - 10)
    XV = {10: 217.3, 11: 217.85, 12: 218.4, 13: 220.0}
    mid = {10: ('/SPI5_SWITCH2_MOSI', (205.975, 61.005), 0.875, (257.1718, 54.46)),
           11: ('/SPI4_SWITCH1_CS_L', (204.95, 61.005), 0.925, (256.944, 55.01)),
           12: ('/SPI5_SWITCH2_MISO', (204.45, 62.75), None, (256.7162, 55.56)),
           13: ('/SW3_FLT_L', (207.1, 63.9), None, (256.4884, 56.11))}
    for k, (net, v, s, far) in mid.items():
        y = yh(k); x = XV[k]
        if s:                                       # down from the via row, then a 45 deg step onto the lane
            head = [P(*v), P(v[0], y - s), P(v[0] + s, y)]
        else:                                       # via beside its lane: one 45 deg step
            head = [P(*v), P(v[0] + abs(y - v[1]), y)]
        pts = head + [P(KL[k] - y, y), P(x, KL[k] - x), P(x, KU[k] - x), P(KU[k] - yN(k), yN(k)), P(*far)]
        path(net, list(v), list(far), pts)
    # k14-21: one diagonal each (x + y from its north-run corner, as F15 left it)
    low = {14: ('/SPI3_SWITCH3_SCK', (224.04, 56.66)), 15: ('/SW3_SNS', (224.2678, 57.21)),
           16: ('/NTC_SW3', (224.4956, 57.76)), 17: ('/SW2_SNS', (224.7235, 58.31)),
           18: ('/NTC_SW1', (224.9513, 58.86)), 19: ('/SW1_SNS', (225.1791, 59.41)),
           20: ('/SW1_FLT_L', (225.4069, 59.96)), 21: ('/SW2_FLT_L', (225.6347, 60.51))}
    drop_c = {21: 134.2232}                         # SW2_FLT_L stays south-west of the 3V3 via
    drop_c[20] = 135.6
    for k in (19, 18, 17):
        drop_c[k] = drop_c[20] + D * (20 - k)
    drop_x = {17: 201.1, 18: 200.425, 19: 199.85, 20: 198.975, 21: 197.9}
    drop_via = {17: (201.1, 59.2), 18: (200.4477, 59.152), 19: (199.8497, 59.2), 20: (198.975, 59.2), 21: (197.9, 59.2)}
    for k, (net, top) in low.items():
        y = yh(k); K = top[0] + top[1]
        if k == 14:
            v = (203.825, 61.005); head = [P(*v), P(v[0], y - 0.475), P(v[0] + 0.475, y)]
        elif k == 15:
            v = (207.15, 64.95); head = [P(*v), P(v[0] + (y - v[1]), y)]
        elif k == 16:
            v0 = (204.55, 65.425); v = (v0[0] + (y - v0[1]), y); head = [P(*v)]
            ops += [{'op': 'via', 'net': net, 'from': list(v0), 'to': P(*v)},
                    {'op': 'bmove', 'net': net, 'a': list(v0), 'b': [202.0, 62.875], 'to': P(*v)}]
            v = v0                                  # the path starts at the old via spot
            head = [P(v0[0] + (y - v0[1]), y)]
        else:
            v = drop_via[k]; x = drop_x[k]; c = drop_c[k]
            head = [P(*v)] + ([P(x, v[1] + (v[0] - x))] if k == 18 else []) + [P(x, x - c), P(c + y, y)]   # NTC_SW1's via sits 0.02 off its vertical
        pts = head + [P(K - y, y), P(*top)]
        path(net, list(v), list(top), pts)
    return ops


out = sys.argv[1]
for name, ops in (('A', area_a()), ('B', area_b()), ('C', area_c())):
    json.dump({'area': name, 'ops': ops}, open(os.path.join(out, f'lanes_{name}.json'), 'w'), indent=1)
    print(name, len(ops), 'ops,', sum(o['op'] == 'via' for o in ops), 'via moves')
