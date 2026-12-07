#!/usr/bin/env python3
"""spec.py OUTDIR -- even spacing for the B.Cu bundles, as explicit edits for apply.py (plain Python).

Nothing is re-routed: every line keeps its path, its order in the bundle, its pads, test points and vias.
Within each run of parallel lines the pitch becomes one number, and where free ground allows it the
tight gaps open up. A via at a bundle end slides along its own inner-layer track onto the new lane.

A  The eight telemetry lines north of U201 (TMP175_ALERT_L, I2C1, BATT_MON, LM_FLT_L, INA228_ALERT_L,
   I2C0): 0.60 mm pitch from TMP175_ALERT_L's y 64.55 (was 0.45 to 0.625), all 0.20 mm wide (east parts
   were 0.15), the four drops to the pull-ups with one 0.5 mm chamfer, the four west diagonals from one
   corner height (y 68.9).
C1, C2  Output cells 1 and 2, the SPI ribbon (MOSI, MISO, CS_L, SCK) and the sense line: 0.70 mm pitch on
   the run north of the switch (was 0.50 to 0.675), 0.90 mm on the long run (was 0.45 to 0.80), 1.10 mm on
   the drops to the vias, counted from R601/R701's SW_VDD (was 0.75 to 1.75); diagonals evenly spaced
   between. Both cells get the same lanes in y. SW1_FLT_L loses its jog at TP602.
C3  Output cell 3: 0.85 mm pitch on the SPI run east (was 0.575 to 0.775), SCK's lane kept and the other
   three moved north (south of SCK is U801's VBAT_PROT pour).
U  Round U401, the tight spots only:
   - RMII TX fan west of the balls (CRS_DV, TX_EN, TXD0, TXD1): gaps 0.10/0.20/0.20 -> 0.30/0.30/0.40 mm. CRS_DV's
     lane 0.2 mm north; TXD0 and TXD1 run straight on from their vias (their jogs north at x 192.3 go).
   - RESET_L against the relay-drive lines T1S_TERM_END and T1S_TERM_DROP: gaps 0.15/0.20 -> 0.35/0.40 mm.
     RESET_L's lane 0.4 mm north (its west leg, not at 45 degrees today, ends 0.4 mm further on), TERM_END's 0.2 mm.
   - RMII RX diagonals north of U401 (REF_CLK, RX_ER, RXD1, RXD0): centre spacing 0.64/0.71/0.88 -> 0.74 mm each.
   - SW3_SNS between NTC_SW3 and SW3_FLT_L south of U401: gaps 0.25/0.15 -> 0.20/0.20 mm on the verticals,
     0.17/0.29 -> 0.23/0.23 mm on the diagonals."""
import json, sys, os

r = lambda v: round(v, 4)
P = lambda x, y: [r(x), r(y)]
ops = {}


def path(area, net, a, b, pts, w=0.2):
    ops.setdefault(area, []).append(dict(op='path', net=net, a=list(a), b=list(b), points=[P(*p) for p in pts], width=w))


def node(area, net, frm, to, ends=1):
    ops[area].append(dict(op='node', net=net, **{'from': list(frm)}, to=P(*to), ends=ends))


def lane_end(area, net, a, b, pts, w=0.2, ends=1):
    """A path whose end b is a via: the via and its inner-layer track end follow the last point."""
    path(area, net, a, b, pts, w)
    if P(*pts[-1]) != P(*b): node(area, net, b, pts[-1], ends)


# ---- A: telemetry lines north of U201 ---------------------------------------------------------------
Y = lambda k: 64.55 + 0.6 * k                       # lanes, k = 0 (TMP175_ALERT_L) .. 7 (I2C0 SCL)
CH = 0.5                                            # chamfer of the four drops
YC = 68.9                                           # corner height of the west diagonals
lane_end('A', '/TMP175_ALERT_L', (143.5, 64.55), (187.55, 64.55), [(143.5, 64.55), (187.55, Y(0))])
lane_end('A', '/I2C1_TEMP_SCL', (141.095, 70.3), (183.13, 65.15), [(141.095, 70.3), (141.095, YC), (141.095 + YC - Y(1), Y(1)), (183.13, Y(1))])
lane_end('A', '/I2C1_TEMP_SDA', (143.02, 70.3), (182.52, 65.75), [(143.02, 70.3), (143.02, YC), (143.02 + YC - Y(2), Y(2)), (182.52, Y(2))])
lane_end('A', '/BATT_MON', (145.2, 73.475), (185.569, 66.275), [(145.2, 73.475), (145.2, YC), (145.2 + YC - Y(3), Y(3)), (185.569, Y(3))])
lane_end('A', '/LM_FLT_L', (157.3, 70.28), (183.739, 66.9), [(157.3, 70.28), (157.3, Y(4) + CH), (157.3 + CH, Y(4)), (183.739, Y(4))])
lane_end('A', '/INA228_ALERT_L', (159.43, 70.3), (184.349, 67.425), [(159.43, 70.3), (159.43, Y(5) + CH), (159.43 + CH, Y(5)), (184.349, Y(5))])
ops['A'].append(dict(op='del', net='/I2C0_TELEMETRY_SDA', layer='In2.Cu', a=[181.3, 67.9], b=[181.275, 67.925]))   # 0.035 mm stub at the via
lane_end('A', '/I2C0_TELEMETRY_SDA', (161.58, 70.3), (181.3, 67.9), [(161.58, 70.3), (161.58, Y(6) + CH), (161.58 + CH, Y(6)), (181.3, Y(6))])
lane_end('A', '/I2C0_TELEMETRY_SCL', (163.705, 70.3), (181.91, 68.4), [(163.705, 70.3), (163.705, Y(7) + CH), (163.705 + CH, Y(7)), (181.91, Y(7))])

# ---- C1, C2: output cells 1 and 2 -------------------------------------------------------------------
YU = lambda i: 110.225 - 0.7 * i                    # run north of the switch, i = 0 SCK (U601's lane today), 1 CS_L, 2 MISO, 3 MOSI
YL = lambda i: 113.4 - 0.9 * i                      # long run
DX = 1.1                                            # pitch of the drops, from SW_VDD's


def cell(area, bus, sw, tp, xv, cw, c1, xr, sns_y, sns_c, ymosi, ends):
    """tp: test-point vertex each line leaves (SCK, CS, MISO, MOSI); xv: its vertical's x; cw: west diagonal's
    x + y for SCK and MOSI; c1: SCK's x - y on the diagonal between the runs; xr: SW_VDD's drop;
    sns_y, sns_c: the sense line's lane and its diagonal's x - y; ymosi: y of MOSI's corner onto its drop;
    ends: the vias at the drops' ends (SNS, SCK, CS, MISO, MOSI)."""
    names = ['SCK', 'CS_L', 'MISO', 'MOSI']
    xd = [xr + DX * (k + 1) for k in range(5)]      # drops: SNS, SCK, CS, MISO, MOSI
    cm = xd[4] - ymosi                              # MOSI's last diagonal
    cd = [sns_c + (cm - sns_c) * k / 4 for k in range(5)]
    path(area, sw + '_SNS', (sns_c + sns_y, sns_y), ends[0], [(sns_c + sns_y, sns_y), (xd[0], xd[0] - cd[0]), (xd[0], ends[0][1])])
    node(area, sw + '_SNS', ends[0], (xd[0], ends[0][1]))
    for i, n in enumerate(names):
        w = cw[0] + (cw[1] - cw[0]) * i / 3         # west diagonal, x + y
        c = c1 + 0.8 * 2 ** 0.5 * i                 # diagonal between the runs, 0.8 mm apart
        e = ends[i + 1]; x, k = xd[i + 1], cd[i + 1]
        pts = [tp[i], (xv[i], w - xv[i]), (w - YU(i), YU(i)), (c + YU(i), YU(i)), (c + YL(i), YL(i)), (k + YL(i), YL(i)), (x, x - k), (x, e[1] if n != 'MOSI' or area != 'C1' else 136.33)]
        if P(*pts[0]) == P(*pts[1]): pts = pts[1:]
        path(area, bus + n, tp[i], e, pts)
        if n == 'MOSI' and area == 'C1':            # the In2 lane ends in two crumbs before the via: lane straight to the via
            ops[area].append(dict(op='del', net=bus + n, layer='In2.Cu', a=[120.5, 136.3], b=[120.54, 136.3]))
            ops[area].append(dict(op='del', net=bus + n, layer='In2.Cu', a=[120.54, 136.3], b=[120.57, 136.33]))
            ops[area].append(dict(op='end', net=bus + n, layer='In2.Cu', **{'from': [120.57, 136.33]}, to=P(x, 136.33)))
            node(area, bus + n, e, (x, 136.33), 0)
        else:
            node(area, bus + n, e, (x, e[1]))


cell('C1', '/SPI4_SWITCH1_', '/SW1', [(74.75, 113.55), (72.65, 113.55), (70.5, 113.55), (68.3, 113.5)], [74.75, 72.65, 70.5, 68.3],
     (185.725, 181.8), -22.4, 115.15, 114.4, -1.35, 116.95,
     [(116.15, 134.68), (117.3, 137.43), (118.625, 135.78), (119.6, 136.88), (120.5, 136.3)])
# SW1_FLT_L: straight on from TP602 (the jog at y 118.5 to 118.925 goes); SW_LHI one pitch west of it
lane_end('C1', '/SW1_FLT_L', (112.4, 118.5), (114.25, 134.13), [(112.4, 118.5), (115.15 - DX, 115.15 - DX + 6.1), (115.15 - DX, 134.13)])
lane_end('C1', '/SW_LHI', (110.0, 118.05), (112.75, 137.98), [(110.0, 118.05), (115.15 - 2 * DX, 115.15 - 2 * DX + 8.05), (115.15 - 2 * DX, 137.98)])

cell('C2', '/SPI5_SWITCH2_', '/SW2', [(149.4, 113.85), (147.4, 113.85), (145.4, 113.95), (143.4, 114.05)], [149.4, 147.4, 145.4, 143.4],
     (260.35, 256.15), 51.6, 187.55, 114.2, 72.4, 115.775,
     [(189.3, 133.03), (190.2, 135.78), (190.95, 138.53), (191.875, 133.58), (192.908, 134.68)])
# SW2_FLT_L: midway between SW_LHI's drop (185.55) and SW_VDD's, still through TP702's centre
lane_end('C2', '/SW2_FLT_L', (185.45, 116.85), (186.35, 130.83), [(185.45, 116.85), (186.55, 117.95), (186.55, 130.83)])

# ---- C3: output cell 3 ------------------------------------------------------------------------------
# SCK stays (a lane further south would cut U801's VBAT_PROT pour); the other three move north of it.
Y3 = lambda i: 109.7 - 0.85 * (3 - i)               # i = 0 MOSI, 1 MISO, 2 CS_L, 3 SCK (kept)
C3 = lambda i: 331.45 + 0.9 * i                     # west diagonals, x + y: MOSI's through TP418, SCK's kept, even between
lane_end('C3', '/SPI3_SWITCH3_MOSI', (217.6, 113.85), (267.35, 107.625), [(217.6, 113.85), (C3(0) - Y3(0), Y3(0)), (267.35, Y3(0))])
lane_end('C3', '/SPI3_SWITCH3_MISO', (219.75, 113.8), (266.25, 108.35), [(219.75, 113.8), (219.75, C3(1) - 219.75), (C3(1) - Y3(1), Y3(1)), (266.25, Y3(1))])
lane_end('C3', '/SPI3_SWITCH3_CS_L', (221.9, 113.7), (268.45, 109.125), [(221.9, 113.7), (221.9, C3(2) - 221.9), (C3(2) - Y3(2), Y3(2)), (268.45, Y3(2))])

# ---- U: tight spots round U401 ----------------------------------------------------------------------
path('U', '/RMII0_T1S_CRS_DV', (191.8, 43.05), (198.0491, 44.9573), [(191.8, 43.05), (192.05, 43.3), (198.0491 - 1.6573, 43.3), (198.0491, 44.9573)], 0.1)
path('U', '/RMII0_T1S_TXD0', (192.25, 44.1), (196.5, 44.45), [(192.25, 44.1), (196.15, 44.1), (196.5, 44.45)], 0.1)
path('U', '/RMII0_T1S_TXD1', (192.2, 44.6), (196.4491, 44.9491), [(192.2, 44.6), (196.4491 - 0.3491, 44.6), (196.4491, 44.9491)], 0.1)
path('U', '/RESET_L', (185.749, 57.0), (193.7802, 52.7698), [(185.749, 57.0), (189.3, 53.3), (193.7802 - 0.5302, 53.3), (193.7802, 52.7698)], [0.2, 0.2, 0.1])
ops['U'][-1]['odd'] = True                          # the west leg is not at 45 degrees (it passes TERM_END's via), as today
path('U', '/T1S_TERM_END', (188.875, 54.475), (194.3, 53.55), [(188.875, 54.475), (189.55, 53.8), (194.05, 53.8), (194.3, 53.55)], [0.15, 0.1, 0.1])
CR = lambda k: 153.9 + 1.05 * k                     # RX diagonals, x - y: REF_CLK (kept), RX_ER, RXD1, RXD0 (kept)
path('U', '/RMII0_T1S_RX_ER', (188.75, 36.7), (198.95, 45.142), [(188.75, 36.7), (CR(1) + 36.7, 36.7), (198.95, 198.95 - CR(1)), (198.95, 45.142)], [0.15, 0.1, 0.1])
path('U', '/RMII0_T1S_RXD1', (188.897, 35.15), (199.3291, 45.0898), [(188.897, 35.15), (CR(2) + 35.15, 35.15), (199.3291, 199.3291 - CR(2)), (199.3291, 45.0898)], [0.15, 0.1, 0.1])
XS, CS3 = 202.3, (139.125 + 140.2) / 2              # SW3_SNS midway between NTC_SW3 and SW3_FLT_L
path('U', '/SW3_SNS', (201.729, 58.779), (207.15, 64.95), [(201.729, 58.779), (XS, 58.779 + XS - 201.729), (XS, XS - CS3), (CS3 + 64.95, 64.95), (207.15, 64.95)], [0.1, 0.1, 0.15, 0.15])

out = sys.argv[1]; os.makedirs(out, exist_ok=True)
for area, o in ops.items():
    for q in o:
        if q['op'] == 'path' and not q.get('odd'):
            for (x0, y0), (x1, y1) in zip(q['points'], q['points'][1:]):
                dx, dy = abs(x1 - x0), abs(y1 - y0)
                assert dx < 1e-3 or dy < 1e-3 or abs(dx - dy) < 2e-3, (q['net'], (x0, y0), (x1, y1))
                assert dx + dy > 0.05, (q['net'], 'short segment', (x0, y0), (x1, y1))
    json.dump(dict(area=area, ops=o), open(f'{out}/{area}.json', 'w'), indent=1)
    print(area, len(o), 'ops')
