#!/usr/bin/env python3
"""What the TPS2HCS08A-Q1's SNS pin and its own ADC give Node60, in numbers.

Sources: TI SLVSHR0 (May 2025) section 6.5 and 8.4.2; NXP S32K3xx data sheet Rev. 14
(ADC and injection-current tables). Part values from schematic pages 6 to 8.
Run: python3 sns.py > sns.txt
"""
import math

RSNS = 698.0          # R605/R705/R805, ohm
CSNS = 4.7e-9         # C604/C704/C804, F
RTAP = 10e3           # R606/R706/R806, ohm
KSNS1, KSNS2 = 5000.0, 1400.0
VREF = (2.76, 2.81, 2.90)   # VADCREFHI min/typ/max, V
T_ISNS = 50e-6        # Isample, minimum, s
ISNS_SAT = 6e-3       # minimum, A
VSNS_ABS = 7.0        # absolute maximum on SNS, V
MCU_VDD, MCU_BITS, MCU_TUE = 3.3, 4096, 6      # LSB, without adjacent-pin injection
MCU_CAD, MCU_RAD = 13.8e-12, 4.6e3
MCU_IINJ = 3e-3

print("Switch's own ADC (10 bit), KSNS1, RSNS 698 ohm")
for name, v in zip(("min", "typ", "max"), VREF):
    lsb_v = v / 1023
    lsb_i = KSNS1 * lsb_v / RSNS
    print(f"  VADCREFHI {name} {v:.2f} V: {lsb_v*1e3:.3f} mV = {lsb_i*1e3:.2f} mA per count, "
          f"full scale {lsb_i*1023:.2f} A, 100 mA = {0.1/lsb_i:.2f} counts, 10 A = {10/lsb_i:.0f} counts")

lsb_mcu = MCU_VDD / MCU_BITS
print("\nMCU ADC (12 bit, 3.3 V reference), if it could read the level")
print(f"  {lsb_mcu*1e3:.3f} mV = {KSNS1*lsb_mcu/RSNS*1e3:.2f} mA per count, "
      f"100 mA = {0.1/KSNS1*RSNS/lsb_mcu:.1f} counts, "
      f"TUE +/-{MCU_TUE} counts = +/-{MCU_TUE*lsb_mcu*1e3:.1f} mV = +/-{MCU_TUE*KSNS1*lsb_mcu/RSNS*1e3:.0f} mA")

print("\nSNS pin voltage and the errors TI gives (KSNS1 ratio; ADC accuracy given at 2.7, 1.4, 0.7 and 0.1 V,\n"
      "interpolated in a straight line between those points, which is this script's choice, not TI's)")
ksns_err = {10: 4, 5: 5, 2.5: 5, 1: 5, 0.5: 7, 0.25: 10, 0.1: 18}
adc_err = [(2.7, 3), (1.4, 3.25), (0.7, 4), (0.1, 15)]     # x1 scale
def adc_at(v):
    if v < 0.1:
        return None
    pts = sorted(adc_err)
    for (v0, e0), (v1, e1) in zip(pts, pts[1:]):
        if v0 <= v <= v1:
            return e0 + (e1 - e0) * (v - v0) / (v1 - v0)
    return pts[-1][1]
for i, ke in ksns_err.items():
    v = i / KSNS1 * RSNS
    a = adc_at(v)
    counts = v / (VREF[1] / 1023)
    if a is None:
        print(f"  {i:>5} A: {v*1e3:7.1f} mV, {counts:6.1f} counts, ratio +/-{ke} %, ADC not given under 0.1 V at x1")
    else:
        print(f"  {i:>5} A: {v*1e3:7.1f} mV, {counts:6.1f} counts, ratio +/-{ke} %, ADC about +/-{a:.1f} % "
              f"(sum +/-{ke+a:.1f} %, root sum square +/-{math.hypot(ke, a):.1f} %)")
print(f"  ADC +/-15 % at 0.1 V is +/-15 mV = +/-{0.015/(VREF[1]/1023):.1f} counts = +/-{0.015/RSNS*KSNS1*1e3:.0f} mA")

tau = RSNS * CSNS
print(f"\nSNS filter: {tau*1e6:.2f} us; to 1 count of 1023 in {tau*math.log(1023)*1e6:.1f} us "
      f"of the {T_ISNS*1e6:.0f} us (minimum) each current conversion lasts")
print(f"MCU sampling: (R606 + RAD) x CAD = {(RTAP+MCU_RAD)*MCU_CAD*1e9:.0f} ns; "
      f"12 bits needs about {(RTAP+MCU_RAD)*MCU_CAD*math.log(4096)*1e6:.1f} us of sample time")

print(f"\nSNS above the MCU's supply: saturated sense current {ISNS_SAT*1e3:.0f} mA (minimum) x RSNS = {ISNS_SAT*RSNS:.2f} V")
print(f"  worst case SNS at its absolute maximum {VSNS_ABS:.0f} V: ({VSNS_ABS} - {MCU_VDD}) / 10 kohm = "
      f"{(VSNS_ABS-MCU_VDD)/RTAP*1e3:.2f} mA into the ADC ball, against NXP's {MCU_IINJ*1e3:.0f} mA")

KSNS2 = 1400                # TI's low-current ratio (OL_ON_EN_CHx = 1); not used while I2t is on (DEC-009)
v2 = 0.1 / KSNS2 * RSNS
lsb = VREF[1] / 1023
print(f"\nKSNS2 (not used with I2t on): 100 mA = {v2*1e3:.2f} mV = {v2/lsb:.1f} counts at x1, "
      f"{8*v2*1e3:.1f} mV = {8*v2/lsb:.0f} counts at x8")
print(f"0.1 V on SNS with KSNS1 is {0.1/RSNS*KSNS1:.2f} A")
