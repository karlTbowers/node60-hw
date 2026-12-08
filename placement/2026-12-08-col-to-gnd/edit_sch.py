#!/usr/bin/env python3
"""edit_sch.py SHEET -- U501 COL (pin 2) to GND through R529 (0R) on the T1S sheet.
Removes pin 2's no-connect flag, labels the pin T1S_COL, and adds R529 with its ground symbol
in the strap box (second row, between R509 and R510). Idempotent: does nothing if R529 is there."""
import re, sys, uuid
p = sys.argv[1]; s = open(p).read()
if '"R529"' in s: sys.exit('R529 already on the sheet')
PATH = re.search(r'\(path "(/[0-9a-f-]+/[0-9a-f-]+)"\s+\(reference "R512"\)', s).group(1)
NS = uuid.UUID('b2c9255e-f2ec-59df-923a-7dced6ffc855')
u = lambda k: str(uuid.uuid5(NS, 'R529-col/' + k))

def block(start):
    d = 0; k = start
    while True:
        if s[k] == '(': d += 1
        elif s[k] == ')':
            d -= 1
            if d == 0: return k + 1
        k += 1

# 1. no-connect on pin 2 goes
nc = re.search(r'\n\t\(no_connect\s+\(at 198\.12 205\.74\)\s+\(uuid "[^"]+"\)\s+\)', s)
assert nc, 'no-connect at COL not found'
s = s[:nc.start()] + s[nc.end():]

def wire(x1, y1, x2, y2, k):
    return f'''\t(wire
\t\t(pts
\t\t\t(xy {x1} {y1}) (xy {x2} {y2})
\t\t)
\t\t(stroke
\t\t\t(width 0)
\t\t\t(type default)
\t\t)
\t\t(uuid "{u(k)}")
\t)
'''
def label(x, y, rot, just, k):
    return f'''\t(label "T1S_COL"
\t\t(at {x} {y} {rot})
\t\t(effects
\t\t\t(font
\t\t\t\t(size 1.27 1.27)
\t\t\t)
\t\t\t(justify {just})
\t\t)
\t\t(uuid "{u(k)}")
\t)
'''
X, Y = 41.91, 355.6             # R529, second row of the strap box, between R509 and R510
new = wire(198.12, 205.74, 195.58, 205.74, 'w-pin') + label(195.58, 205.74, 180, 'right bottom', 'l-pin')
new += wire(X, 351.79, X, 349.25, 'w-top') + label(X, 349.25, 90, 'left bottom', 'l-res')
new += wire(X, 359.41, X, 361.95, 'w-bot')

# 2. R529: R527's block (same library part), upright, text laid out as the 10k straps
a = s.find('\n\t(symbol\n\t\t(lib_id "DropOut_Resistor:AC0402JR-070RL")\n\t\t(at 378.46 386.08 90)') + 1
assert a > 0, 'R527 not found'
r = s[a:block(a)]
assert '"R527"' in r
r = r.replace('(at 378.46 386.08 90)', f'(at {X} {Y} 0)').replace('(at 378.46 386.08 0)', f'(at {X} {Y} 0)')
def prop(r, name, x, y):
    m = re.search(r'(\(property "%s" "[^"]*"\s+\(at )[-\d.]+ [-\d.]+ \d+(\)[\s\S]*?\(effects\s+\(font\s+\(size [\d.]+ [\d.]+\)\s+\))' % name, r)
    assert m, name
    return r[:m.start()] + m.group(1) + f'{x} {y} 0' + m.group(2) + '\n\t\t\t\t(justify left)' + r[m.end():]
r = prop(r, 'Reference', 44.45, 352.373)
r = prop(r, 'Value', 44.45, 354.151)
r = prop(r, 'Case', 44.45, 355.929)
r = prop(r, 'MPN', 44.45, 357.707)
r = r.replace('"R527"', '"R529"')
ids = re.findall(r'\(uuid "([^"]+)"\)', r)
for n, old in enumerate(ids): r = r.replace(old, u(f'r{n}'))
new += r + '\n'

# 3. its ground symbol: R512's, moved
a = s.find('\n\t(symbol\n\t\t(lib_id "power:GND")\n\t\t(at 86.36 340.36 0)') + 1
assert a > 0
g = s[a:block(a)]
nums = sorted(int(n) for n in re.findall(r'#PWR0(\d+)', s))
ref = f'#PWR0{nums[-1] + 1}'
g = g.replace('(at 86.36 340.36 0)', f'(at {X} 361.95 0)').replace('(at 86.36 345.26 0)', f'(at {X} 366.85 0)').replace('#PWR05027', ref)
for n, old in enumerate(re.findall(r'\(uuid "([^"]+)"\)', g)): g = g.replace(old, u(f'g{n}'))
new += g + '\n'

# 4. the sheet's design note
old = 'TXCLK/RXPI, COL, XTO unused: no-connect.'
assert old in s
s = s.replace(old, 'TXCLK/RXPI, XTO unused: no-connect.\\n  COL unused in RMII -> VSS through R529 (0R; data sheet: tie to VSS in RMII mode).')

# insert before the first placed symbol
i = s.find('\n\t(symbol\n\t\t(lib_id ') + 1
s = s[:i] + new + s[i:]
open(p, 'w').write(s)
print('R529 added,', ref)
