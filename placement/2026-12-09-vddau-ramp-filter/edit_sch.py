#!/usr/bin/env python3
"""edit_sch.py cap|res REGULATORS_SHEET [LIBRARY_SYM] -- the ramp filter on VDDAU_AON (user, 2026-12-09).
  cap: C312, 22 uF 1210 (GCM32ER71A226KE12L, C307's part), from VDDAU_AON to GND, drawn right of R301.
  res: R301 from the 0 ohm link AC0402JR-070RL to AC0402FR-0749R9L (49.9 ohm), taken from LIBRARY_SYM, and the
       sheet's design notes.
Each step is idempotent."""
import re, sys, uuid
step, p = sys.argv[1], sys.argv[2]
s = open(p).read()
NS = uuid.UUID('b2c9255e-f2ec-59df-923a-7dced6ffc855')
u = lambda k: str(uuid.uuid5(NS, 'VDDAU-ramp-filter/' + k))

def block(t, start):
    d = 0; k = start
    while True:
        if t[k] == '(': d += 1
        elif t[k] == ')':
            d -= 1
            if d == 0: return k + 1
        k += 1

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

if step == 'cap':
    if '"C312"' in s: sys.exit('C312 already on the sheet')
    X, Y = 160.02, 77.47                                   # C312, level with C302
    i = s.find('"Reference" "C307"'); a = s.rfind('\n\t(symbol\n', 0, i) + 1
    c = s[a:block(s, a)]
    m = re.search(r'\(at ([-\d.]+) ([-\d.]+) 0\)', c); x0, y0 = float(m.group(1)), float(m.group(2))
    def shift(mo):
        return f'(at {round(float(mo.group(1)) - x0 + X, 4):g} {round(float(mo.group(2)) - y0 + Y, 4):g} {mo.group(3)})'
    c = re.sub(r'\(at ([-\d.]+) ([-\d.]+) (\d+)\)', shift, c).replace('"C307"', '"C312"')
    for n, old in enumerate(re.findall(r'\(uuid "([^"]+)"\)', c)): c = c.replace(old, u(f'c{n}'))
    a = s.find('\n\t(symbol\n\t\t(lib_id "power:GND")\n\t\t(at 127 83.82 0)') + 1
    assert a > 0, 'GND symbol under C302 not found'
    g = s[a:block(s, a)]
    nums = sorted(int(n) for n in re.findall(r'#PWR0(\d+)', s)); ref = f'#PWR0{nums[-1] + 1}'
    def shift2(mo):
        return f'(at {round(float(mo.group(1)) - 127 + X, 4):g} {mo.group(2)} {mo.group(3)})'
    g = re.sub(r'\(at ([-\d.]+) ([-\d.]+) (\d+)\)', shift2, g).replace(re.search(r'#PWR0\d+', g).group(0), ref)
    for n, old in enumerate(re.findall(r'\(uuid "([^"]+)"\)', g)): g = g.replace(old, u(f'g{n}'))
    new = wire(152.4, 71.12, X, 71.12, 'w-rail') + wire(X, 71.12, X, 73.66, 'w-top') + wire(X, 81.28, X, 83.82, 'w-gnd')
    new += f'''\t(junction
\t\t(at 152.4 71.12)
\t\t(diameter 0)
\t\t(color 0 0 0 0)
\t\t(uuid "{u('j')}")
\t)
'''
    new += c + '\n' + g + '\n'
    i = s.find('\n\t(symbol\n\t\t(lib_id ') + 1
    s = s[:i] + new + s[i:]
    open(p, 'w').write(s); print('C312 added,', ref)

elif step == 'res':
    L = open(sys.argv[3]).read()
    OLD, NEW = 'AC0402JR-070RL', 'AC0402FR-0749R9L'
    i = s.find('"Reference" "R301"'); a = s.rfind('\n\t(symbol\n', 0, i) + 1; e = block(s, a); r = s[a:e]
    if f'DropOut_Resistor:{NEW}' in r: sys.exit('R301 is already 49.9 ohm')
    assert f'(lib_id "DropOut_Resistor:{OLD}")' in r
    b = L.find(f'\n\t(symbol "{NEW}"') + 1; assert b > 0, 'the library has no ' + NEW
    new_def = L[b:block(L, b)].replace(f'(symbol "{NEW}"', f'(symbol "DropOut_Resistor:{NEW}"', 1)
    new_def = '\n'.join('\t' + ln if ln else ln for ln in new_def.split('\n'))
    def libval(name):
        m = re.search(r'\(property "%s" "((?:[^"\\]|\\.)*)"' % name, new_def); assert m, name; return m.group(1)
    r = r.replace(f'(lib_id "DropOut_Resistor:{OLD}")', f'(lib_id "DropOut_Resistor:{NEW}")')
    for name in ('Value', 'Datasheet', 'Description', 'Manufacturer', 'MPN', 'DigiKey_PN', 'Mouser_PN', 'Temperature_Grade'):
        m = re.search(r'\(property "%s" "((?:[^"\\]|\\.)*)"' % name, r); assert m, name
        r = r[:m.start(1)] + libval(name) + r[m.end(1):]
    # a jumper has no Tolerance, Power or Voltage field: R301 gets them, on the row its Case text is on (the symbol
    # is turned 90 degrees, so its text is centred and its fields carry the angle 90): "+-1%  50V  0402"
    have = set(re.findall(r'\(property "(\w+)"', r))
    cx, cy = 143.51, 71.12
    case = re.search(r'(\(property "Case" "[^"]*"\s+\(at )([-\d.]+) ([-\d.]+) 90\)', r); assert case
    ky = float(case.group(3))
    r = r[:case.start()] + case.group(1) + f'147.7 {ky} 90)' + r[case.end():]
    def fld(name, x, y, rot, show):
        hide = '' if show else '\n\t\t\t(hide yes)'
        return f'''
\t\t(property "{name}" "{libval(name)}"
\t\t\t(at {x} {y} {rot}){hide}
\t\t\t(show_name no)
\t\t\t(do_not_autoplace no)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t)
\t\t)'''
    add = ''
    if 'Tolerance' not in have: add += fld('Tolerance', 138.6, ky, 90, True)
    if 'Voltage' not in have: add += fld('Voltage', 142.9, ky, 90, True)
    if 'Power' not in have: add += fld('Power', cx, cy, 0, False)
    k = r.find('(property "Case"'); k = block(r, k)
    r = r[:k] + add + r[k:]
    s = s[:a] + r + s[e:]
    if f'(symbol "DropOut_Resistor:{NEW}"' not in s:
        i = s.find('\n\t(lib_symbols') + 1; e2 = block(s, i) - 1
        s = s[:e2].rstrip('\t') + new_def + '\n\t' + s[e2:]
    if s.count(f'(lib_id "DropOut_Resistor:{OLD}")') == 0:          # nothing else on this sheet uses the 0 ohm 0402
        a = s.find(f'\n\t\t(symbol "DropOut_Resistor:{OLD}"') + 1
        if a > 0: s = s[:a] + s[block(s, a):].lstrip('\n')
    for old, rep in (
        ('0R debug links (project default: every regulator output): R on each *_REG -> rail, 0603 rated 2 A.',
         '0R debug links (project default: every regulator output): R on each *_REG -> rail, 0603 rated 2 A (R301: 0402, 49.9R, see U301).'),
        ('thermal pad to GND. COUT 2.2uF 10V 0603 (datasheet: 1-200 uF effective, ESR 1 mOhm-5 Ohm), CIN 1uF 100V.',
         'thermal pad to GND. COUT 2.2uF 10V 0603 (datasheet: 1-200 uF effective, ESR 1 mOhm-5 Ohm), CIN 1uF 100V.\\n'
         '  Ramp filter (user, 2026-12-09): R301 49.9R + C312 22uF after U301. LAN8670 Table 7-2 asks a supply ramp of 300 us/V or slower;\\n'
         '  U301 has no soft start and charges the rail at its current limit (180-690 mA into 2.3 uF: 3-13 us/V). With the filter the\\n'
         '  first slope is 333 us/V (tau 1.1 ms). R301 carries 0.9 mA awake (PHY 570 uA + R515 through INH): 45 mV, 57 mV with the\\n'
         '  force-on shunt; VDDAU >= 3.19 V (PHY min 3.135 V). R301 is still the removable link. Measure the ramp at TP301 at bring-up.'),
    ):
        assert old in s, old
        s = s.replace(old, rep)
    open(p, 'w').write(s); print('R301 ->', NEW)
