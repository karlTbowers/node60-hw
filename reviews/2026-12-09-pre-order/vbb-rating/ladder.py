#!/usr/bin/env python3
"""ladder.py -- the LM74910H overvoltage cut-off as built and with a ladder that would keep it under the output
switches' 28 V continuous rating. LM74910H-Q1 SNOSDE6C: V(OVR) 0.585 / 0.6 / 0.63 V, V(OVF) 0.533 / 0.55 / 0.573 V,
V(UVLOF) 0.533 / 0.55 / 0.573 V. Resistors 1 %; tolerance of a tap ratio as docs/src/lib/lm74910h.ts has it."""
def ladder(tag, r204, r205, r206, r207):
    rt = r204 + r205 + r206 + r207; rov = r207; ruv = r205 + r206 + r207; rmon = r206 + r207
    tol = lambda rb: 2 * 0.01 * (1 - rb / rt)
    print(f"{tag}: R206 {r206/1e3:g}k, R207 {r207/1e3:g}k")
    print(f"  cut-off rising  {0.585*rt/rov*(1-tol(rov)):.1f} / {0.6*rt/rov:.1f} / {0.63*rt/rov*(1+tol(rov)):.1f} V")
    print(f"  reconnect       {0.533*rt/rov*(1-tol(rov)):.1f} / {0.55*rt/rov:.1f} / {0.573*rt/rov*(1+tol(rov)):.1f} V")
    print(f"  undervoltage, falling {0.55*rt/ruv:.2f} V; BATT_MON ratio {rmon/rt:.5f}")
ladder("As built", 107e3, 2e3, 7.87e3, 2.1e3)
ladder("Under 28 V at the top of the tolerance", 107e3, 2e3, 7.15e3, 2.74e3)
