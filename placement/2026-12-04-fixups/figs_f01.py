#!/usr/bin/env python3
"""figs_f01.py BASE T3 OUTDIR -- pictures for decision F01 (rule areas): KiCad's own layer SVGs
cropped to a window in board mm, with the rule areas drawn over them (today's position solid,
the position on main before the hand route dashed). KiCad's Python."""
import sys, os, subprocess, base64, pcbnew
base, t3, out = sys.argv[1:4]
B = pcbnew.LoadBoard(base); mm = pcbnew.ToMM
e = B.GetBoardEdgesBoundingBox(); OX, OY = mm(e.GetLeft()), mm(e.GetTop()); W, H = mm(e.GetWidth()), mm(e.GetHeight())
def layer_svg(board, layers):
    f = os.path.join(out, 'tmp_' + layers.replace(',', '_') + '.svg')
    subprocess.run(['kicad-cli', 'pcb', 'export', 'svg', '--mode-single', '--layers', layers, '--exclude-drawing-sheet',
                    '--fit-page-to-board', '-o', f, board], check=True, capture_output=True)
    d = base64.b64encode(open(f, 'rb').read()).decode(); os.remove(f)
    return f'<image href="data:image/svg+xml;base64,{d}" x="{OX}" y="{OY}" width="{W}" height="{H}"/>'
def rect(b, colour, dash=False, label=None, lx=None, ly=None, size=0.9):
    x0, y0, x1, y1 = b
    s = f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" fill="{colour}" fill-opacity="{0 if dash else 0.12}" stroke="{colour}" stroke-width="{0.12 if dash else 0.2}"' + (' stroke-dasharray="0.6 0.4"' if dash else '') + '/>'
    if label: s += f'<text x="{x0 if lx is None else lx}" y="{(y0-0.4) if ly is None else ly}" font-size="{size}" font-family="Helvetica,Arial" fill="{colour}" font-weight="600">{label}</text>'
    return s
def page(view, body, name):
    x0, y0, x1, y1 = view
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0} {y0} {x1-x0} {y1-y0}" width="{(x1-x0)*14:.0f}" height="{(y1-y0)*14:.0f}">'
           f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" fill="#1b1f24"/>{body}</svg>')
    open(os.path.join(out, name), 'w').write(svg); print('wrote', name)

# A: the part areas and T1S_PINS_U501, around U501 and U401/Y401
A = [layer_svg(base, 'B.Cu,Edge.Cuts'), '<g opacity="0.55">' + layer_svg(base, 'F.Cu') + '</g>']
A += [rect((151.825, 39.375, 160.175, 47.725), '#9aa4ad', True),
      rect((151.82, 34.33, 160.18, 42.67), '#4fc3f7', False, 'ESCAPE_U501 (new)', 151.82, 33.9),
      rect((154.0, 45.5, 156.55, 47.55), '#9aa4ad', True, 'old T1S_PINS', 156.8, 47.4, 0.7),
      rect((154.0, 40.45, 156.55, 42.5), '#ffb74d', False, 'T1S_PINS_U501 (new)', 156.8, 42.4, 0.7),
      rect((187.884, 50.145, 193.174, 54.735), '#9aa4ad', True),
      rect((187.08, 48.16, 192.37, 52.74), '#ce93d8', False, 'UNDER_Y401 (new)', 175.6, 50.0),
      rect((179.41, 38.70, 184.59, 43.30), '#a5d6a7', False, 'UNDER_Y501 (kept, unchanged)', 179.41, 38.25),
      rect((191.88, 42.44, 209.97, 60.53), '#80cbc4', False, 'ESCAPE_U401 (kept)', 194.5, 42.0)]
A += ['<text x="147" y="57.3" font-size="0.9" font-family="Helvetica,Arial" fill="#cfd8dc">Dashed grey: the same area on main before the hand route (U501 and Y401 have moved since).</text>']
page((146, 32, 214, 58), ''.join(A), 'F01_A.svg')

# B: In2 with the old window line at y 70, tracks south of it in red
red = []
ids = pcbnew.In2_Cu
for t in B.GetTracks():
    if t.GetClass() in ('PCB_TRACK', 'PCB_ARC') and t.GetLayer() == ids and max(mm(t.GetStart().y), mm(t.GetEnd().y)) > 70.0:
        red.append(f'<line x1="{mm(t.GetStart().x)}" y1="{mm(t.GetStart().y)}" x2="{mm(t.GetEnd().x)}" y2="{mm(t.GetEnd().y)}" stroke="#ff5252" stroke-width="0.6" stroke-linecap="round"/>')
Bb = [layer_svg(base, 'In2.Cu,Edge.Cuts'), ''.join(red),
      '<line x1="40" y1="70" x2="270" y2="70" stroke="#ffeb3b" stroke-width="0.3" stroke-dasharray="1.5 1"/>',
      '<text x="42" y="68.8" font-size="2.2" font-family="Helvetica,Arial" fill="#ffeb3b" font-weight="600">y 70: SIGNAL_WINDOW_In2Cu_1 above (no pours), POWER_ONLY_In2Cu_1 below (no tracks)</text>',
      f'<text x="42" y="36" font-size="2.2" font-family="Helvetica,Arial" fill="#ff5252" font-weight="600">Red: the {len(red)} In2 track segments south of y 70 that the old keep-out forbids</text>']
page((39, 29, 271, 141), ''.join(Bb), 'F01_B.svg')

# C: the T1S trunk on F.Cu with a coupling area over it
C = [layer_svg(base, 'F.Cu,Edge.Cuts'),
     rect((140.6, 45.6, 169.4, 46.4), '#9aa4ad', True, 'old T1S_COUPLED_F (trunk was here, y 46)', 140.6, 45.2, 0.8),
     rect((144.6, 47.7, 171.3, 50.2), '#4fc3f7', False, 'T1S_COUPLED_F over today\'s trunk (trial)', 144.6, 51.3, 0.8),
     '<text x="157" y="47.5" font-size="0.7" font-family="Helvetica,Arial" fill="#ffeb3b">gap 0.885 mm</text>',
     '<text x="146" y="49.7" font-size="0.7" font-family="Helvetica,Arial" fill="#ffeb3b">gap 0.985 mm</text>',
     '<text x="133" y="53.3" font-size="0.8" font-family="Helvetica,Arial" fill="#cfd8dc">The rule asks a 0.14 to 0.16 mm gap between T1S_P and T1S_N inside the area.</text>']
page((131, 42, 179, 54), ''.join(C), 'F01_C.svg')

# The change as made (F01 A): added areas solid, areas already on the board thin grey
D = [layer_svg(t3, 'B.Cu,Edge.Cuts'), '<g opacity="0.55">' + layer_svg(t3, 'F.Cu') + '</g>',
     rect((151.82, 34.33, 160.18, 42.67), '#4fc3f7', False, 'ESCAPE_U501 (added)', 151.82, 33.9),
     rect((154.0, 40.45, 156.55, 42.5), '#ffb74d', False, 'T1S_PINS_U501 (added)', 156.8, 42.4, 0.7),
     rect((187.08, 48.16, 192.37, 52.74), '#ce93d8', False, 'UNDER_Y401 (added)', 175.6, 50.0),
     rect((179.41, 38.70, 184.59, 43.30), '#9aa4ad', True, 'UNDER_Y501 (already there)', 179.41, 38.25),
     rect((191.88, 42.44, 209.97, 60.53), '#9aa4ad', True, 'ESCAPE_U401 (already there)', 194.5, 42.0),
     '<text x="147" y="57.3" font-size="0.9" font-family="Helvetica,Arial" fill="#cfd8dc">Also added: POWER_ONLY_In3Cu_1 over the whole board on In3 (tracks not allowed, vias allowed). No copper changed.</text>']
page((146, 32, 214, 58), ''.join(D), 'F01_change.svg')
