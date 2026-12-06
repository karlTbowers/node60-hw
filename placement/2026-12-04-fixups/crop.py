#!/usr/bin/env python3
"""crop.py OUT.svg X0,Y0,X1,Y1 LAYERS LABEL=BOARD [LABEL=BOARD ...] [--mark X,Y,TEXT ...] -- KiCad's layer SVG of
each board cropped to a window in board mm, side by side with a label: the before/after pictures of a fix-up.
Plain Python plus kicad-cli."""
import sys, subprocess, base64, os, re, tempfile
out, view, layers = sys.argv[1], [float(v) for v in sys.argv[2].split(',')], sys.argv[3]
boards = [a.split('=', 1) for i, a in enumerate(sys.argv[4:], 4) if '=' in a and sys.argv[i - 1] != '--mark']
marks = [sys.argv[i + 1].split(',', 2) for i, a in enumerate(sys.argv) if a == '--mark']
x0, y0, x1, y1 = view; w, h = x1 - x0, y1 - y0; gap = w * 0.04; top = h * 0.12
parts = []
for i, (label, board) in enumerate(boards):
    f = tempfile.mktemp(suffix='.svg')
    subprocess.run(['kicad-cli', 'pcb', 'export', 'svg', '--mode-single', '--layers', layers, '--exclude-drawing-sheet',
                    '--fit-page-to-board', '-o', f, board], check=True, capture_output=True)
    s = open(f).read(); os.remove(f)
    vb = [float(v) for v in re.search(r'viewBox="([^"]+)"', s)[1].split()]
    # board edge box: the export's page is the board outline; read it from pcbnew-free means: Edge.Cuts origin passed in env
    ox, oy = [float(v) for v in os.environ.get('BOARD_ORIGIN', '40,30').split(',')]
    d = base64.b64encode(s.encode()).decode(); dx = i * (w + gap)
    parts.append(f'<svg x="{dx}" y="{top}" width="{w}" height="{h}" viewBox="{x0} {y0} {w} {h}"><rect x="{x0}" y="{y0}" width="{w}" height="{h}" fill="#1b1f24"/>'
                 f'<image href="data:image/svg+xml;base64,{d}" x="{ox}" y="{oy}" width="{vb[2]}" height="{vb[3]}"/>'
                 + ''.join(f'<circle cx="{m[0]}" cy="{m[1]}" r="{w*0.03}" fill="none" stroke="#ffeb3b" stroke-width="{w*0.006}"/><text x="{float(m[0])+w*0.035}" y="{float(m[1])}" font-size="{w*0.03}" fill="#ffeb3b" font-family="Helvetica,Arial">{m[2]}</text>' for m in marks)
                 + '</svg>'
                 f'<text x="{dx}" y="{top*0.7}" font-size="{top*0.55}" font-family="Helvetica,Arial" font-weight="600" fill="#222">{label}</text>')
W = len(boards) * w + (len(boards) - 1) * gap
open(out, 'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h+top}" width="{W*40:.0f}" height="{(h+top)*40:.0f}"><rect width="{W}" height="{h+top}" fill="#fff"/>{"".join(parts)}</svg>')
print('wrote', out)
