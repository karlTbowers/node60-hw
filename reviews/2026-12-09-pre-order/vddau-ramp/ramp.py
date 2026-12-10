#!/usr/bin/env python3
"""ramp.py -- VDDAU_AON's rise at the LAN8670 against Microchip's 300 us/V, as the board is and with an RC after U301.
Data sheet figures: LAN8670 DS60001573K Table 7-2 (ramp rate, VDDAU 3.135 V min), Table 7-4 (VDDAU 570 uA typical);
TPS7B81-Q1 SBVS370F (current limit 180/510/690 mA, 3.3 V +/-1.5 %, no soft start). Capacitor worst cases are
estimates (tolerance, DC bias, temperature), not read from Murata's data."""
V = 3.3; LIMIT = 300.0                       # us/V, minimum
print("As the board is: U301 charges C302 + C509 + C510 = 2.31 uF at its current limit")
for i in (0.180, 0.510, 0.690):
    slew = i / 2.31e-6                       # V/s
    print(f"  {i*1e3:.0f} mA: {slew/1e3:.0f} V/ms = {1e6/slew:.1f} us/V, {LIMIT/(1e6/slew):.0f} x faster than the limit")
I_LOAD = 570e-6 + 3.3 / 10e3                 # PHY typical + R515 through INH
I_BENCH = I_LOAD + 3.3 / 14.4e3              # + the force-on shunt (R436 + R437 + R515)
print(f"\nLoad through the resistor: {I_LOAD*1e3:.2f} mA awake, {I_BENCH*1e3:.2f} mA with the force-on shunt, 0.056 mA asleep")
print("\nRC after U301 (U301's output taken as a step, the worst case):")
print("  R     C nominal  C worst   tau nom/worst   first slope nom/worst   10-90 % nom/worst   drop awake/bench   VDDAU min")
for r, c, cw in ((33.0, 22e-6, 14.6e-6), (49.9, 22e-6, 14.6e-6), (100.0, 22e-6, 14.6e-6), (49.9, 10e-6, 7.3e-6), (33.0, 44e-6, 29.2e-6)):
    t, tw = r * c, r * cw
    first = lambda tau: tau / V * 1e6        # us/V at t = 0
    avg = lambda tau: 2.197 * tau / (0.8 * V) * 1e6
    d1, d2 = r * 1.01 * I_LOAD, r * 1.01 * I_BENCH
    print(f"  {r:5.1f} {c*1e6:5.0f} uF   {cw*1e6:5.1f} uF  {t*1e3:4.2f} / {tw*1e3:4.2f} ms   {first(t):4.0f} / {first(tw):4.0f} us/V          "
          f"{avg(t):4.0f} / {avg(tw):4.0f} us/V     {d1*1e3:3.0f} / {d2*1e3:3.0f} mV       {3.3*0.985-d2:.3f} V")
