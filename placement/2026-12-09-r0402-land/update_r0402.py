#!/usr/bin/env python3
"""update_r0402.py IN.kicad_pcb OUT.kicad_pcb -- give every R_0402_1005Metric footprint on the board the land of the
library's footprint as of dropout-kicad-library's 0402 thin-film alternates change (2026-12-09): pads 0.59 x 0.64 at
+/-0.465 (were 0.59 x 0.60 at +/-0.455), courtyard 1.82 x 0.94 (1.80 x 0.90), fab outline 1.0 x 0.525, new description.
Text edit of the footprint blocks only; positions, nets, fields and text stay."""
import re, sys
s = open(sys.argv[1]).read()
def block(t, start):
    d = 0; k = start
    while True:
        if t[k] == '(': d += 1
        elif t[k] == ')':
            d -= 1
            if d == 0: return k + 1
        k += 1
out = []; last = 0; n = 0
for m in re.finditer(r'\(footprint "DropOut_Resistor_SMD:R_0402_1005Metric"', s):
    a = m.start(); e = block(s, a); b = s[a:e]; b0 = b
    b = re.sub(r'(\(pad "[12]" smd roundrect\s+\(at )(-?)0\.455( 0(?: [-\d.]+)?\)\s+\(size )0\.59 0\.6\)', r'\g<1>\g<2>0.465\g<3>0.59 0.64)', b)
    b = re.sub(r'\(start -0\.9 (-?)0\.45\)(\s+)\(end 0\.9 (-?)0\.45\)', r'(start -0.91 \g<1>0.47)\2(end 0.91 \g<3>0.47)', b)
    b = re.sub(r'\(start -0\.5 (-?)0\.25\)(\s+)\(end 0\.5 (-?)0\.25\)', r'(start -0.5 \g<1>0.2625)\2(end 0.5 \g<3>0.2625)', b)
    b = b.replace('envelope of Yageo AC0402 and Panasonic ERJ-2G/ERJ-2R datasheets', 'envelope of Yageo AC0402, Panasonic ERJ-2G/ERJ-2R/ERA-2A, Susumu RG1005, Vishay TNPW0402 and Stackpole RNCF0402 datasheets')
    assert b.count('0.465') == 2 and b.count('0.59 0.64') == 2 and '0.2625' in b and '0.91' in b, 'a footprint did not match the expected form'
    out.append(s[last:a]); out.append(b); last = e; n += 1
out.append(s[last:])
open(sys.argv[2], 'w').write(''.join(out))
print(n, 'footprints updated')
