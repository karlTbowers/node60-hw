#!/usr/bin/env python3
"""edit_sch.py REGULATORS_SHEET MCU_SHEET -- U302 MODE/SYNC (pin 13) on two strap positions (user, 2026-12-09).
The pin's direct tie to GND goes; the pin becomes the net 3V3_MAIN_MODE with R313 (2.2k) to 3V3_MAIN, fitted
(forced PWM; user, 2026-12-09), and R314 (2.2k) to GND, not fitted (auto mode, as the board was until then). The resistor's library symbol comes from the
MCU sheet, which already uses it. Idempotent: does nothing if R313 is there."""
import re, sys, uuid
p, mcu = sys.argv[1], sys.argv[2]
s = open(p).read(); m = open(mcu).read()
if '"R313"' in s: sys.exit('R313 already on the sheet')
NS = uuid.UUID('b2c9255e-f2ec-59df-923a-7dced6ffc855')
u = lambda k: str(uuid.uuid5(NS, 'U302-mode-strap/' + k))
PATH = re.search(r'\(path "(/[0-9a-f-]+/[0-9a-f-]+)"\s+\(reference "R310"\)', s).group(1)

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

# 1. the resistor's library symbol, from the MCU sheet's lib_symbols
LIB = 'DropOut_Resistor:AC0402JR-072K2L'
if f'(symbol "{LIB}"' not in s:
    a = m.find(f'\n\t\t(symbol "{LIB}"') + 1
    assert a > 0
    lib = m[a:block(m, a)]
    i = s.find('\n\t(lib_symbols') + 1
    e = block(s, i) - 1                      # the closing bracket of lib_symbols
    s = s[:e].rstrip('\t') + lib + '\n\t' + s[e:]

# 2. pin 13's wire down to its GND symbol goes; the GND symbol moves under R314
X, YU, YN, YD = 102.87, 191.77, 198.12, 204.47      # strap column: R313 centre, node, R314 centre
w = re.search(r'\n\t\(wire\s+\(pts\s+\(xy 118\.11 177\.8\) \(xy 118\.11 180\.34\)\s+\)[\s\S]*?\(uuid "[^"]+"\)\s+\)', s)
assert w, 'wire from pin 13 to GND not found'
s = s[:w.start()] + s[w.end():]
a = s.find('\n\t(symbol\n\t\t(lib_id "power:GND")\n\t\t(at 118.11 180.34 0)') + 1
assert a > 0
g = s[a:block(s, a)]; g0 = g
assert '#PWR03006' in g
dy = 210.82 - 180.34
def shift(mo):
    return f'(at {round(float(mo.group(1)) - 118.11 + X, 4):g} {round(float(mo.group(2)) + dy, 4):g} {mo.group(3)})'
g = re.sub(r'\(at ([-\d.]+) ([-\d.]+) (\d+)\)', shift, g)
s = s.replace(g0, g)

# 3. the two resistors: R422's block (the same part) from the MCU sheet
a = m.find('"Reference" "R422"'); a = m.rfind('\n\t(symbol\n', 0, a) + 1
r0 = m[a:block(m, a)]
src_path = re.search(r'\(path "([^"]+)"', r0).group(1)
def prop(r, name, x, y, size=None):
    mo = re.search(r'(\(property "%s" "[^"]*"\s+\(at )[-\d.]+ [-\d.]+ \d+(\)[\s\S]*?\(effects\s+\(font\s+\(size [\d.]+ [\d.]+\)\s+\)\s+)\(justify left\)' % name, r)
    assert mo, name
    return r[:mo.start()] + mo.group(1) + f'{x} {y} 0' + mo.group(2) + '(justify right)' + r[mo.end():]
def resistor(ref, y, dnp):
    r = r0.replace('(at 693.42 405.13 0)', f'(at {X} {y} 0)')
    tx = X - 2.54                                    # text on the left, right-justified
    r = prop(r, 'Reference', tx, round(y - 3.227, 3))
    r = prop(r, 'Value', tx, round(y - 1.449, 3))
    r = prop(r, 'Voltage', tx, round(y + 0.329, 3))
    r = prop(r, 'Tolerance', round(tx - 4.826, 3), round(y + 0.329, 3))
    r = prop(r, 'Case', tx, round(y + 2.107, 3))
    r = prop(r, 'MPN', tx, round(y + 3.885, 3))
    r = r.replace('"R422"', f'"{ref}"').replace(src_path, PATH)
    r = r.replace('(dnp yes)', f'(dnp {"yes" if dnp else "no"})')
    for n, old in enumerate(re.findall(r'\(uuid "([^"]+)"\)', r)): r = r.replace(old, u(f'{ref}-{n}'))
    return r + '\n'
new = resistor('R313', YU, False) + resistor('R314', YD, True)

# 4. R313's supply symbol: the +3V3 symbol over R310, copied
a = s.find('\n\t(symbol\n\t\t(lib_id "power:+3V3")\n\t\t(at 190.5 187.96 0)') + 1
assert a > 0, '3V3_MAIN symbol over R310 not found'
v = s[a:block(s, a)]
nums = sorted(int(n) for n in re.findall(r'#PWR0(\d+)', s))
old_ref = re.search(r'#PWR0\d+', v).group(0); ref = f'#PWR0{nums[-1] + 1}'
def shift2(mo):
    return f'(at {round(float(mo.group(1)) - 190.5 + X, 4):g} {round(float(mo.group(2)), 4):g} {mo.group(3)})'
v = re.sub(r'\(at ([-\d.]+) ([-\d.]+) (\d+)\)', shift2, v).replace(old_ref, ref)
for n, old in enumerate(re.findall(r'\(uuid "([^"]+)"\)', v)): v = v.replace(old, u(f'v{n}'))
new += v + '\n'

# 5. wires, the net label, the junction and the population note
new += wire(118.11, 177.8, 113.03, 177.8, 'w-pin') + wire(113.03, 177.8, 113.03, YN, 'w-down') + wire(113.03, YN, X, YN, 'w-node')
new += wire(X, round(YU + 3.81, 2), X, YN, 'w-up')
new += wire(X, YN, X, round(YD - 3.81, 2), 'w-dn') + wire(X, round(YD + 3.81, 2), X, 210.82, 'w-gnd')
new += f'''\t(junction
\t\t(at {X} {YN})
\t\t(diameter 0)
\t\t(color 0 0 0 0)
\t\t(uuid "{u('j')}")
\t)
\t(label "3V3_MAIN_MODE"
\t\t(at 113.03 196.85 90)
\t\t(effects
\t\t\t(font
\t\t\t\t(size 1.27 1.27)
\t\t\t)
\t\t\t(justify left bottom)
\t\t)
\t\t(uuid "{u('l')}")
\t)
\t(text "MODE strap: fit one, never none.\\nR313 = forced PWM (fitted)\\nR314 = auto mode (NOSTUFF)"
\t\t(exclude_from_sim no)
\t\t(at 60.96 195.58 0)
\t\t(effects
\t\t\t(font
\t\t\t\t(size 1.0 1.0)
\t\t\t)
\t\t\t(justify left top)
\t\t)
\t\t(uuid "{u('t')}")
\t)
'''

# 6. the sheet's design notes
for old, rep in (
    ('MODE/SYNC = GND (auto PFM/PWM).',
     'MODE/SYNC on a strap (user, 2026-12-09): R313 2.2k to 3V3_MAIN, fitted = forced PWM (> 1.6 V; 5.5 V abs max);\\n'
     '  R314 2.2k to GND, not fitted = auto PFM/PWM (< 1 V). Fit one, never none (TI: do not float). In auto mode the\\n'
     '  frequency folds back at light load with spread spectrum off (7.3.7, 7.4.3.2); forced PWM holds 2.2 MHz. TI allows no FPWM in soft start,\\n'
     '  so the strap following the output changes nothing at start-up. With R302 out 3V3_MAIN is unpowered: R313 then gives auto mode.\\n'
     '  A clock on the pin (0.2-2.5 MHz) synchronizes it: inject at R314 pad 1.'),
    ('Measure in PWM: MODE/SYNC = GND is auto mode, so load it above the PFM range.',
     'Measure in PWM: R313 fitted (forced PWM) is PWM at any load; with the strap on R314 (auto mode) load it above the PFM range.'),
):
    assert old in s, old
    s = s.replace(old, rep)

i = s.find('\n\t(symbol\n\t\t(lib_id ') + 1
s = s[:i] + new + s[i:]
open(p, 'w').write(s)
print('R313, R314 added,', ref)
