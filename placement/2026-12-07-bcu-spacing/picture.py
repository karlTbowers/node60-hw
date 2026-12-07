#!/usr/bin/env python3
"""render.py OUT.svg X0,Y0,X1,Y1 LABEL=DUMP.json ... [--names] -- B.Cu tracks, pads and vias of each dump, stacked."""
import sys, json, hashlib
out = sys.argv[1]; x0, y0, x1, y1 = [float(v) for v in sys.argv[2].split(',')]
items = [a.split('=', 1) for a in sys.argv[3:] if '=' in a]; names = '--names' in sys.argv
w, h = x1 - x0, y1 - y0; top = max(0.8, h * 0.05); gap = 0.6
def col(net):
    if net in ('GND',): return '#9aa0a6'
    hh = int(hashlib.md5(net.encode()).hexdigest()[:6], 16); return 'hsl(%d,75%%,%d%%)' % (hh % 360, 35 + hh // 360 % 20)
body = ''
for n, (label, f) in enumerate(items):
    d = json.load(open(f)); oy = n * (h + top + gap)
    s = f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" fill="#f7f7f4"/>'
    for net, zn, pts, holes in d.get('fills', []):
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        if max(xs) < x0 or min(xs) > x1 or max(ys) < y0 or min(ys) > y1: continue
        path = ''.join('M' + ' L'.join(f'{p[0]},{p[1]}' for p in ring) + 'Z' for ring in [pts] + holes)
        s += f'<path d="{path}" fill-rule="evenodd" fill="{"#e4e7ea" if net == "GND" else col(net)}" fill-opacity="{1 if net == "GND" else 0.28}"/>'
    for ref, num, net, l, t, r, b, px, py in d['pads']:
        if r < x0 or l > x1 or b < y0 or t > y1: continue
        s += f'<rect x="{l}" y="{t}" width="{r-l}" height="{b-t}" fill="#d8c9a0" stroke="#b09a60" stroke-width="0.01"/>'
    for net, ax, ay, bx, by, wd, c, nc in d['tracks']:
        if max(ax, bx) < x0 or min(ax, bx) > x1 or max(ay, by) < y0 or min(ay, by) > y1: continue
        s += f'<line x1="{ax}" y1="{ay}" x2="{bx}" y2="{by}" stroke="{col(net)}" stroke-width="{wd}" stroke-linecap="round"/>'
    for net, vx, vy, vw, vd in d['vias']:
        if not (x0 - 1 < vx < x1 + 1 and y0 - 1 < vy < y1 + 1): continue
        s += f'<circle cx="{vx}" cy="{vy}" r="{vw/2}" fill="{"#c8c8c8" if net in ("GND","/VBAT_IN","/VBAT_PROT","3V3_MAIN") or net.startswith("/OUT") else "#444"}"/><circle cx="{vx}" cy="{vy}" r="{vd/2}" fill="#fff"/>'
    if names:
        seen = set()
        for net, ax, ay, bx, by, wd, c, nc in sorted(d['tracks'], key=lambda t: -((t[3]-t[1])**2 + (t[4]-t[2])**2)):
            mx, my = (ax + bx) / 2, (ay + by) / 2
            if net in seen or not (x0 < mx < x1 and y0 < my < y1): continue
            seen.add(net); s += f'<text x="{mx}" y="{my-0.12}" font-size="{w*0.009}" fill="#000" font-family="Helvetica" text-anchor="middle">{net.split("/")[-1]}</text>'
    for gx in range(int(x0 // 5 + 1) * 5, int(x1) + 1, 5): s += f'<text x="{gx}" y="{y0+h*0.02}" font-size="{w*0.009}" fill="#a00" font-family="Helvetica">{gx}</text><line x1="{gx}" y1="{y0}" x2="{gx}" y2="{y1}" stroke="#a00" stroke-width="0.01" stroke-dasharray="0.2 0.4"/>'
    for gy in range(int(y0 // 5 + 1) * 5, int(y1) + 1, 5): s += f'<text x="{x0+0.1}" y="{gy}" font-size="{w*0.009}" fill="#a00" font-family="Helvetica">{gy}</text><line x1="{x0}" y1="{gy}" x2="{x1}" y2="{gy}" stroke="#a00" stroke-width="0.01" stroke-dasharray="0.2 0.4"/>'
    body += f'<text x="0" y="{oy+top*0.75}" font-size="{top*0.7}" font-family="Helvetica" font-weight="600">{label}</text><svg x="0" y="{oy+top}" width="{w}" height="{h}" viewBox="{x0} {y0} {w} {h}">{s}</svg>'
H = len(items) * (h + top + gap) - gap; side = max(w, H)
open(out, 'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 {-(side-H)/2} {side} {side}" width="2400" height="2400"><rect x="0" y="{-(side-H)/2}" width="{side}" height="{side}" fill="#fff"/><g transform="translate({(side-w)/2},0)">{body}</g></svg>')
