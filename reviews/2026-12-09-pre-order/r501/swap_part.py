#!/usr/bin/env python3
"""swap_part.py T1S_SHEET LIBRARY_SYM -- R501 (U501 RBIAS, 12.4k) from Yageo AC0402FR-0712K4L (1 %, 100 ppm/K) to
Susumu RG1005P-1242-B-T5 (0.1 %, 25 ppm/K), user 2026-12-09. Same symbol shape, footprint and place on the sheet;
the fields, the sheet's copy of the library symbol and the design note change. Idempotent."""
import re, sys
p, lib = sys.argv[1], sys.argv[2]
s = open(p).read(); L = open(lib).read()
OLD, NEW = 'AC0402FR-0712K4L', 'RG1005P-1242-B-T5'
if f'(lib_id "DropOut_Resistor:{NEW}")' in s: sys.exit('R501 is already the new part')

def block(t, start):
    d = 0; k = start
    while True:
        if t[k] == '(': d += 1
        elif t[k] == ')':
            d -= 1
            if d == 0: return k + 1
        k += 1

# 1. the sheet's copy of the library symbol: the old part's goes (only R501 used it), the new part's comes in
assert s.count(f'(lib_id "DropOut_Resistor:{OLD}")') == 1
a = s.find(f'\n\t\t(symbol "DropOut_Resistor:{OLD}"') + 1
assert a > 0
e = block(s, a)
b = L.find(f'\n\t(symbol "{NEW}"') + 1
assert b > 0
new_def = L[b:block(L, b)].replace(f'(symbol "{NEW}"', f'(symbol "DropOut_Resistor:{NEW}"', 1)
new_def = '\n'.join('\t' + ln if ln else ln for ln in new_def.split('\n'))
s = s[:a] + new_def + s[e:]

# 2. R501's own fields, from the library symbol
i = s.find('"Reference" "R501"'); a = s.rfind('\n\t(symbol\n', 0, i) + 1; e = block(s, a)
r = s[a:e]
assert f'DropOut_Resistor:{OLD}' in r
def libval(name):
    m = re.search(r'\(property "%s" "((?:[^"\\]|\\.)*)"' % name, new_def); assert m, name; return m.group(1)
r = r.replace(f'(lib_id "DropOut_Resistor:{OLD}")', f'(lib_id "DropOut_Resistor:{NEW}")')
for name in ('Datasheet', 'Description', 'Manufacturer', 'MPN', 'DigiKey_PN', 'Mouser_PN', 'Temperature_Grade', 'Tolerance', 'Power', 'Voltage', 'Case'):
    m = re.search(r'\(property "%s" "((?:[^"\\]|\\.)*)"' % name, r); assert m, name
    r = r[:m.start(1)] + libval(name) + r[m.end(1):]
assert libval('Value') == '12.4k' and libval('Footprint') == 'DropOut_Resistor_SMD:R_0402_1005Metric'
# "±0.1%" is wider than "±1%": the voltage moves right, as in the library symbol's own layout (7.62 mm after the tolerance)
m = re.search(r'(\(property "Voltage" "[^"]*"\s+\(at )291\.846( 199\.719 0\))', r); assert m
r = r[:m.start()] + m.group(1) + '294.64' + m.group(2) + r[m.end():]
# the library symbol has a Notes field: add it, hidden, after Case
k = r.find('(property "Case"'); k = block(r, k)
r = r[:k] + f'''
\t\t(property "Notes" "{libval('Notes')}"
\t\t\t(at 284.48 199.39 0)
\t\t\t(hide yes)
\t\t\t(show_name no)
\t\t\t(do_not_autoplace no)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t)
\t\t)''' + r[k:]
s = s[:a] + r + s[e:]

# 3. the sheet's design note
old = 'RBIAS 12.4k 1 % (Microchip reference).'
assert old in s
s = s.replace(old, 'RBIAS 12.4k 0.1 %, 25 ppm/K thin film (R501; Microchip: within 1 % over the whole temperature range).')
open(p, 'w').write(s)
print('R501 ->', NEW)
