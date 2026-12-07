#!/usr/bin/env python3
"""picture.py OUT.svg LABEL=BOARD [LABEL=BOARD ...] -- the via rings round J910 (VBAT_IN) and J911 (GND) on each
board, one column per board: the terminal's hole, its B.Cu land and every via within 11.5 mm. KiCad's Python."""
import sys, math, pcbnew
out = sys.argv[1]; boards = [a.split('=', 1) for a in sys.argv[2:]]
TERM = [("J910", "VBAT_IN"), ("J911", "GND")]; R = 11.5; P = 26.0; G = 1.5; T = 3.0
mm = pcbnew.ToMM; parts = []
for col, (label, path) in enumerate(boards):
    b = pcbnew.LoadBoard(path); fps = {f.GetReference(): f for f in b.GetFootprints()}
    vias = [(mm(t.GetPosition().x), mm(t.GetPosition().y)) for t in b.GetTracks() if t.GetClass() == "PCB_VIA"]
    for row, (ref, net) in enumerate(TERM):
        c = fps[ref].GetPosition(); cx, cy = mm(c.x), mm(c.y)
        x0, y0 = col * (P + G), T + row * (P + G + T)
        near = [(x - cx, y - cy) for x, y in vias if math.hypot(x - cx, y - cy) <= R]
        parts.append(f'<text x="{x0}" y="{y0 - 0.8}" font-size="1.5" font-family="Helvetica,Arial" font-weight="600" fill="#222">{ref} ({net}): {label}, {len(near)} vias</text>'
                     f'<g transform="translate({x0 + P / 2},{y0 + P / 2})"><rect x="{-P / 2}" y="{-P / 2}" width="{P}" height="{P}" rx="0.6" fill="#2d5aa0"/>'
                     f'<circle r="6.5" fill="#c9a24a"/><circle r="4.9" fill="#2d5aa0"/><circle r="4.65" fill="#111"/>'
                     + ''.join(f'<circle cx="{x:.3f}" cy="{y:.3f}" r="0.225" fill="#e8eef7"/><circle cx="{x:.3f}" cy="{y:.3f}" r="0.125" fill="#14233d"/>' for x, y in near) + '</g>')
W = len(boards) * (P + G) - G; H = len(TERM) * (P + G + T) - G
open(out, 'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-1 -1 {W + 2} {H + 2}" width="{(W + 2) * 30:.0f}" height="{(H + 2) * 30:.0f}"><rect x="-1" y="-1" width="{W + 2}" height="{H + 2}" fill="#fff"/>{"".join(parts)}</svg>')
print("wrote", out)
