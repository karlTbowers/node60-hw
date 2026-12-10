#!/usr/bin/env python3
"""K501 (Omron G6KU-2F-Y-T1 DC3): coil voltage needed to set or reset against what the H-bridge gives, hot.
Omron K106-E1-16: 3 V coil, 64 ohm +/-10 % and must set/reset 75 % max, both at a coil temperature of 23 C;
copper about 0.4 %/C (Omron's own figure, Precautions). Diodes DMC2710UVQ: RDS(on) maxima at 25 C."""
V_MUST_23 = 0.75 * 3.0        # V, worst-case relay at 23 C
V_TYP_23 = 0.50 * 3.0         # V, average relay: Omron's graph, T1 type, read at 23 C
R_COIL_23, TC = 64.0, 0.004
R_P, R_N = 0.9, 0.5           # ohm max at 25 C: P-channel at VGS -2.5 V, N-channel at 2.5 V (the gates get 3.3 V)
HOT_FET = 1.5                 # allowance for RDS(on) at 125 C (from the data sheet's curves, about)
def need(t, v23=V_MUST_23): return v23 * (1 + TC * (t - 23))
def coil(t, rail, r23=R_COIL_23 * 0.9):   # lowest coil resistance = largest share lost in the FETs
    rc = r23 * (1 + TC * (t - 23)); rf = (R_P + R_N) * (1 + (HOT_FET - 1) * max(0, t - 25) / 100)
    return rail * rc / (rc + rf)
print("coil C | needs, worst relay | needs, average relay | gets at 3.30 V | at 3.27 V (U302's minimum) | at 3.10 V (supervisor's floor)")
for t in (-40, 23, 85, 105, 115, 125):
    print(f"{t:6} | {need(t):5.2f} V | {need(t, V_TYP_23):5.2f} V | {coil(t, 3.30):5.2f} V | {coil(t, 3.27):5.2f} V | {coil(t, 3.10):5.2f} V")
for rail in (3.40, 3.30, 3.27, 3.10):
    t = 23
    while coil(t, rail) >= need(t): t += 0.5
    print(f"rail {rail:.2f} V: a worst-case relay sets up to a coil temperature of about {t - 0.5:.0f} C")
