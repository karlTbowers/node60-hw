#!/usr/bin/env python3
"""Divider range and error budget of the four NTC channels (GATE-TMP-01).

    python3 ntc_budget.py

Circuit (all four alike): 3V3_MAIN - 10 k (ERA-3AEB103V, 0.1 %, 25 ppm/K) - node - NCU18XH103F6SRB - GND, 100 nF C0G
on the node, the node straight to a precision ADC channel of ADC2; VREFH = 3V3_MAIN, VREFL = GND, so the reading
is a ratio and the rail's own tolerance drops out.

Figures used:
  NCU18XH103F6SRB (Murata product data sheet, updated 2025-05-29): 10 k +/-1 % at 25 C; B(25/50) 3380 K +/-1 %;
  B(25/85) 3434 K, B(25/100) 3455 K (reference values); maximum operating current 0.1 mA at 25 C (the current that
  heats the part 0.1 C: 0.1 mA squared x 10 k = 0.1 mW at its 1 mW/C dissipation constant), rising with temperature
  on the data sheet's curve; maximum voltage 5 V.
  S32K3xx data sheet Rev. 14, SAR ADC: TUE +/-6 LSB at 12 bit (precision channels, no injection); input capacitance
  13.8 pF; pin leakage up to about 1.5 uA over the pad types with an analog function.
R(T) here is from the B values (3380 K to 50 C, then through 3434 at 85 and 3455 at 100, the same slope beyond):
an approximation. Firmware needs Murata's resistance table for this part, not these numbers.
"""
import math
RPU, VREF, LSB = 10e3, 3.3, 3.3 / 4095
def B(t):
    pts = [(50, 3380.0), (85, 3434.0), (100, 3455.0)]
    if t <= 50: return 3380.0
    if t <= 85: return 3380 + (t - 50) * (3434 - 3380) / 35
    return 3434 + (t - 85) * (3455 - 3434) / 15
def R(t): return 10e3 * math.exp(B(t) * (1 / (t + 273.15) - 1 / 298.15))
def ratio(r): return r / (r + RPU)
print(f"{'T':>5} {'R ntc':>9} {'node':>7} {'code':>5} {'LSB/C':>6} | {'NTC tol':>8} {'pull-up':>8} {'ADC':>6} {'leak':>6} {'self':>6} | {'sum':>6} {'I mA':>6} {'limit':>6}")
rows = []
for t in (-40, -20, 0, 25, 50, 85, 105, 125, 150):
    r = R(t); v = VREF * ratio(r); code = v / LSB
    sens = abs(ratio(R(t + 0.5)) - ratio(R(t - 0.5))) * 4095            # LSB per C
    dRdT = abs(R(t + 0.5) - R(t - 0.5)) / r                              # 1/C
    tol = 0.01 + 0.01 * B(t) * abs(1 / (t + 273.15) - 1 / 298.15)        # NTC resistance tolerance at T
    e_ntc = tol / dRdT
    e_pu = (0.001 + 25e-6 * abs(t - 25)) / dRdT                          # pull-up at the same temperature as the NTC
    e_adc = 6 / sens
    e_leak = 1.5e-6 * (r * RPU / (r + RPU)) / LSB / sens
    i = VREF / (r + RPU); p = i * i * r; e_self = p / 1e-3               # 1 mW/C
    ilim = math.sqrt(0.1e-3 / r)                                         # the current for 0.1 C of self-heating
    tot = e_ntc + e_pu + e_adc + e_leak + e_self
    rows.append((t, r, v, code, sens, e_ntc, e_pu, e_adc, e_leak, e_self, tot, i, ilim))
    print(f"{t:5d} {r / 1e3:8.2f}k {v:6.3f}V {code:5.0f} {sens:6.1f} | {e_ntc:7.2f}C {e_pu:7.2f}C {e_adc:5.2f}C {e_leak:5.2f}C {e_self:5.2f}C | {tot:5.2f}C {i * 1e3:6.3f} {ilim * 1e3:6.3f}{'  over' if i > ilim else ''}")
print("\nsum = every term at its limit, added straight (the worst case, not a likely one); leak = 1.5 uA bound, which is the hot-end figure")
print(f"node stays between {min(x[2] for x in rows):.3f} V and {max(x[2] for x in rows):.3f} V of {VREF} V: {100 * min(x[2] for x in rows) / VREF:.1f} % to {100 * max(x[2] for x in rows) / VREF:.1f} % of full scale")
# sampling: charge taken per conversion from the 100 nF, and the offset it makes through the divider at a sample rate
q = 13.8e-12 * VREF
for f in (100, 1000, 10000):
    print(f"sampling at {f:5d} Hz: up to {q * f * 1e9:5.1f} nA drawn; through 5 k that is {q * f * 5e3 / LSB:4.1f} LSB (worst case: the sample capacitor starts at the other rail each time)")
